# Flaky test cause matrix

Use the signal observed in step 1 of the method to pick the likeliest cause,
then confirm it with the listed probe before applying the fix.

| Signal | Likely cause | Probe | Fix at the source |
| --- | --- | --- | --- |
| Fails alone, more often in CI or under load | Fixed sleep or timeout guess | Run with CPU load or slowed dependency; failure rate rises | Wait on a completion signal or poll the condition under a named deadline |
| Passes alone, fails after certain other tests | State leaked by an earlier test | Bisect preceding tests until one polluter plus the victim reproduces | Rebuild state per test or fix the polluter's teardown |
| Fails only in parallel runs | Shared database rows, files, ports, or singletons | Run with parallelism 1 versus N; give each worker a unique namespace | Per-worker fixtures, unique temp paths and ports, no global mutation |
| Fails near midnight, month end, DST, or on another machine's timezone | Direct system clock or locale | Freeze the clock at boundary times; change TZ and locale | Inject or wrap the clock; pin timezone and locale in the test setup |
| Different failing assertion values each run | Unseeded randomness or unordered collections | Log and fix the seed; sort before comparing | Seed per test and print the seed on failure; assert on order-independent shapes |
| Fails when an external service is slow or changes | Live remote dependency | Point at a stub; failure disappears | Test double for the suite, scheduled contract tests against the real service |
| Any test fails late in long runs | Leaked connections, handles, or temp files | Shrink pool size to one and make exhaustion throw | Release resources in every path; fail on teardown errors |
| A previously quiet artifact appears in the repo or temp dir | A test writes outside its sandbox | Check for the artifact after each test in sequence | Validate target paths at each layer; refuse writes outside the sandbox in test mode |

## Polling helper shape

```text
wait_for(condition, description, deadline = CONFIG.wait_limit, interval = short):
    start = now()
    loop:
        value = condition()          # re-read fresh state every iteration
        if value: return value
        if now() - start > deadline:
            fail("timed out waiting for " + description)
        sleep(interval)
```

Keep `wait_limit` in one configurable place rather than as literals in tests.
Consider aborting the suite early via a smoke check when the awaited service is
down, so every async test does not run to its full deadline.

## Polluter bisection

Given an ordered list of tests that run before a victim:

1. Confirm the victim passes alone and fails after the full list.
2. Run the first half followed by the victim. If it fails, keep that half;
   otherwise keep the second half.
3. Repeat until one test remains. Confirm by running only that test then the
   victim.

When the symptom is a leaked artifact rather than a failing victim, run tests one
at a time and stop at the first test after which the artifact exists.

Sources: Martin Fowler, "Eradicating Non-Determinism in Tests" (2011); obra/superpowers
systematic-debugging skill references on condition-based waiting and root-cause
tracing with polluter bisection.
