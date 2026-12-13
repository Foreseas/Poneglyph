---
name: stabilize-flaky-tests
description: "Diagnose and fix nondeterministic tests that pass and fail without code changes: timing guesses, order dependence and test pollution, shared state in parallel runs, real clocks, unseeded randomness, remote services, resource leaks. Use when CI fails intermittently, a test passes alone but fails in the suite, or someone proposes retries or longer sleeps. Gives the reproduction commands per runner (pytest, Jest, Go, Playwright, RSpec), polluter bisection tools, and the rule that a fix is proven only by the previously failing combination passing many times."
metadata:
  version: "1.0.3"
  tags: "flaky-tests, nondeterminism, testing, async, test-isolation, ci, sleep, timeout, test-pollution, quarantine, pytest-randomly, detect-test-pollution, rspec-bisect, go-test-shuffle, jest-randomize, repeat-each"
  requires: "code-reading, test-execution"
  example-task: "Our CI suite fails about one run in five with a different test each time, but every test passes when run alone; make it reliable."
  resources: "references/cause-matrix.md"
  status: "verified"
  verified-by: "Jest CLI docs (--randomize, --seed), pytest-randomly README, asottile/detect-test-pollution README, Go cmd/go test flags (-shuffle), Playwright test CLI docs (--repeat-each, --fail-on-flaky-tests), read 2026-12-12; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without and 20/20 with the previous version"
  not-checked: "RSpec and JUnit flags were not re-read in this pass"
---

# Stabilize flaky tests

Inputs: the failing test or suite, output from several failing runs, how CI
runs it (order, parallel workers, shared fixtures, timezone, resources), and
the code paths it touches. Output: the classified cause, a fix at the source
of nondeterminism, and repeat-run evidence. If nothing can be run, give a
reasoned diagnosis marked unreproduced.

## Decision rules

- Never accept retries, longer sleeps or skip as the fix; they hide the defect, and the defect may be a real race in product code. Quarantine only with an owner and a deadline.
- Fails alone: timing guess or uncontrolled input (clock, seed, timezone, locale, network). Fails only after other tests: pollution; fix the polluter, not the victim. Fails only in parallel: shared rows, files, ports or singletons; give each worker its own namespace.
- Replace a fixed sleep with a wait on the real condition (event or polling a fresh read) under a named, central deadline; the timeout message names the condition. A fixed delay is valid only when the behaviour under test is itself timed (debounce), measured from the trigger.
- Control inputs at their seam: injected or frozen clock (`jest.useFakeTimers()`, freezegun or time-machine, Go `testing/synctest`), seeded randomness with the seed printed, pinned `TZ` and locale, test doubles plus scheduled contract tests for remote services.
- Make leaks fail where they happen: pool size 1 with exhaustion throwing, teardown errors failing the run.

## Reproduce first (commands)

| Runner | Repeat | Random order | Find the polluter |
| --- | --- | --- | --- |
| pytest | `pytest -p no:randomly --count=50 test_x.py::t` (pytest-repeat) | pytest-randomly is on once installed; replay with `-p randomly --randomly-seed=N` | `detect-test-pollution --failing-test test_x.py::t --tests ./tests` |
| Jest | loop `jest -t name` or `--runInBand` vs default workers | `jest --randomize --seed 1234` (jest-circus, order within a file) | bisect by file lists with `--runTestsByPath` |
| Go | `go test -run TestX -count=200 -race` | `go test -shuffle=on` (prints seed), replay `-shuffle=N` | halve the `-run` regex |
| Playwright | `npx playwright test --repeat-each=50 --workers=4` | not built in | `--fail-on-flaky-tests` in CI so retries cannot hide it |
| RSpec | `rspec spec/x_spec.rb:12` in a loop | `rspec --order random --seed N` | `rspec --seed N --bisect` |

Record which combination fails: alone, full suite, shuffled, CI worker count,
under CPU load. That combination is the regression test for the fix.

Cause, probe and fix table plus a polling helper:
[cause matrix](references/cause-matrix.md).

## Controlling time per runtime

| Runtime | Seam | Advance |
| --- | --- | --- |
| .NET 8+ | inject `TimeProvider`; tests use `FakeTimeProvider` (Microsoft.Extensions.TimeProvider.Testing) | `tp.Advance(TimeSpan.FromMinutes(5))` |
| Jest / Vitest | `useFakeTimers()` plus `setSystemTime(...)` | `advanceTimersByTimeAsync(ms)` when promises are involved |
| Python | injected clock, or `time_machine.travel(..., tick=False)` | `traveller.shift(...)` / move_to |
| Go 1.25+ | `testing/synctest` bubble (fake clock for goroutines in the bubble) | fake time advances only when every goroutine in the bubble is durably blocked |

- The synchronous `advanceTimersByTime` does not flush promise callbacks between timers; code that awaits inside a timer never resumes. Use the async variant.
- Fake the clock the code actually reads: monotonic timers (`time.monotonic`, `Stopwatch`, `performance.now`) are separate from wall-clock time.
- Global time freezing can break libraries that measure elapsed time (TLS, HTTP client timeouts); prefer an injected clock at the unit's seam.
- Pin boundary cases as explicit tests: DST switch days in the tested zone, month end, leap day, 23:59:59.999, and a run with `TZ` set to a zone other than UTC.
- Compute expected values from the fake clock, never from a second real `now()` call in the assertion.

## Method

1. Reproduce with the table above; capture the seed and worker count.
2. Classify with the cause matrix; trace the bad value back to where it was produced, logging clock, seed, working directory and stack just before the suspect operation through a channel the runner does not swallow.
3. Fix at the source: polluter's setup or teardown, condition waits, seams for clock and randomness, per-worker fixtures, released resources.
4. Prove it: the failing combination passes 50 to 200 times, plus shuffled and parallel runs; for timing causes also under artificial load.

## Boundaries

A failing interleaving that reflects a production race is a product bug:
database race conditions skill. Property-based generators: property-based
testing skill. Running tests against shared or live environments is not
authorized by this skill. Done when the cause is named, the fix is at the
source, the proving runs pass and any quarantine has an owner and deadline.
