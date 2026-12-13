---
name: change-legacy-code
description: "Change, fix or restructure code that has no tests without breaking behaviour anyone depends on: find change points and test points, break only the dependencies that block a harness with signature-preserving moves, pin current behaviour (bugs included) with characterization or approval tests, define the new behaviour with worked examples agreed with the owner, check coverage and mutation strength, review every snapshot diff deliberately, then change in small separately shipped steps with an explicit rollback plan. Use for untested legacy modules, monster methods, hard-wired databases, statics and singletons, or a risky rewrite. Sprout or wrap when a harness is out of reach; parallel-run only side-effect-free code."
metadata:
  version: "1.0.3"
  tags: "legacy-code, legacy, untested-code, no-tests, code-without-tests, inherited-codebase, brownfield, afraid-to-change, edit-and-pray, cover-and-modify, characterization-test, characterization-tests, pinning-test, golden-master, approval-test, approval-tests, snapshot-test, combination-approvals, safety-net-before-refactor, refactor-safely, refactor-without-tests, seam, seams, object-seam, link-seam, import-seam, enabling-point, dependency-breaking, break-dependencies, parameterize-constructor, extract-interface, subclass-and-override, extract-and-override, introduce-instance-delegator, adapt-parameter, break-out-method-object, sprout-method, sprout-class, wrap-method, wrap-class, effect-sketch, pinch-point, interception-point, scratch-refactoring, monster-method, god-class, singleton-in-tests, static-call-in-tests, constructor-does-work, mikado-method, mikado-graph, tidy-first, structure-vs-behavior-commit, branch-by-abstraction, parallel-run, scientist-experiment, mutation-testing-safety-net, approval-tests, snapshot-testing, mutation-testing, scientist, sprout-method, wrap-method"
  requires: "code-reading, code-editing, test-execution"
  example-task: "This 600-line InvoiceService.process() has no tests, news up its own database client and calls a static TaxTable; I need to add a late-fee rule and fix a rounding bug without breaking the monthly reports finance builds on its output."
  resources: "references/dependency-breaking.md, references/background.md"
  status: "verified"
  verified-by: "previous library text (Feathers seams, Mikado, branch by abstraction, GitHub Scientist); mutation tool pages for Stryker, mutmut and PIT opened 2026-12-12; rollback guidance is engineering practice, not a cited source; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "current versions of the named testing tools; behaviour of approval tools' update flags"
---

# Change legacy code

Inputs: the change in one sentence, the code around it, how it is built and
run, and who consumes its outputs (reports, files, APIs). Output: test points,
the dependency-breaking moves, characterization tests, the change in small
commits, and evidence that unchanged behaviour stayed unchanged.

## Decision rules

- Classify first: behaviour change, bug fix, or structure only. Ship structure and behaviour in separate commits or pull requests; a reviewer cannot verify a mixed diff.
- Pin before you change. Characterization tests assert what the code does today, bugs included; a known bug gets a test named for it that you flip in the fix commit, not silently.
- Pinning describes the old behaviour; it does not define the new one. Before coding, write worked examples of the new rule with the person who owns it (rounding, zero, negative, boundary, an example that must not change) and turn them into tests that fail first. Those examples, not whatever the new code outputs, define the expected difference.
- Test at the nearest pinch point a harness can reach (a public method or output both paths flow through), not at every private method; never reach private members by reflection.
- Break dependencies with the least invasive, signature-preserving move (in .NET adding an optional parameter is binary breaking: keep the old overload and delegate): parameter with production default, extract interface, extract-and-override factory or getter, instance delegator for a static, adapt parameter, break out method object. Use the IDE's automated refactorings and change nothing else in that commit.
- No harness reachable today: sprout (new tested method or class called from the old code) or wrap (new code before or after the old call). Record the debt where the old code lives.
- Snapshot and approval tests (ApprovalTests, Jest `toMatchSnapshot`, syrupy) must scrub or freeze timestamps, ids, random values, hash ordering and locale formatting (freeze the source when the value carries business meaning), or they fail randomly and get re-approved blindly. Compare floats with an explicit tolerance only when the old code itself is not exact.
- Review snapshot diffs deliberately after the change: read every changed snapshot, tie each to one agreed example or the written intent, and never run approve-all or `--update` to get green (forbid it in CI). A diff nobody can explain is a bug or a hidden dependency, not noise.
- Measure what the pins reach: line and branch coverage of the change region and its callers before touching it; add inputs for every uncovered branch that the change can affect. Coverage shows reach, not strength, so also prove the harness can fail: run mutation testing scoped to the changed file (Stryker for JS/TS/C#, mutmut for Python, PIT for Java) or hand-break the change point; a surviving mutant there means the pin is too weak.
- Mock only what blocks the harness (network, clock, database you cannot fake cheaply). Over-mocked characterization tests pin the call sequence, not the behaviour, and block every later refactoring.
- Plan the way back before the change ships: each commit reverts alone, or the revert order is written down and tried; put the behaviour change in its own deploy or behind a flag or config switch; name the signals that trigger a revert (output diff on live inputs, error rate, the consumers' totals) and who watches them; check that data written by the new code is still readable by the old code, or that the revert includes the data fix; keep the flag until a full cycle (for example one month-end report) matched. Tell consumers of the output about intended differences before release.
- Large moves: Mikado graph (try, note breakages, revert to green, do leaves first) or branch by abstraction for a widely used dependency; every step releasable.
- Rewrite of a computation that must match the old one: parallel run (Scientist-style: run both, return old, log mismatches) only for side-effect-free code; scrub expected differences before counting mismatches.

## Method

1. Change points, then an effect sketch forward to everything observable; choose test points.
2. Try to construct the code at the test point; name each blocker (separation or sensing) and apply one move from [dependency breaking](references/dependency-breaking.md).
3. Write characterization tests from real inputs (production-shaped samples, recorded requests) plus edge cases; run them twice to catch nondeterminism; check coverage of the change point and a mutation pass.
4. Refactor only what the change needs, in its own commit, tests green.
5. Make the behaviour change test-first in its own commit; update only the tests that describe intended changes.
6. Compare outputs before and after on the same inputs (reports, files), review each diff against the agreed examples, and document every intended difference together with the rollback steps.

Background on seams, effect sketches and Mikado: [background](references/background.md).

## Boundaries

Flaky characterization tests: stabilize flaky tests skill. Finding when a
behaviour changed: bisect regressions skill. Schema changes under the code:
live schema migration skill. Done when the change ships with pins at its test
points, structure and behaviour were separate commits, and no unintended
output difference remains.
