---
name: write-property-based-tests
description: "Write, review and triage property-based tests that check a rule over a whole input domain, such as a config parser that crashes on odd inputs: choose the strongest property the code supports (roundtrip, oracle, model, postcondition, metamorphic), build valid generators instead of filtering, test stateful APIs with command sequences, add coverage-guided fuzzing with timeout, memory and size caps, replace any disabled per-example deadline with generator bounds, a test timeout and a memory limit, and classify shrunk counterexamples as code bug, wrong property or ambiguous spec."
metadata:
  version: "1.0.1"
  tags: "property-based-testing, pbt, generative-testing, quickcheck, hypothesis, fast-check, proptest, jqwik, scalacheck, generators, strategies, shrinking, counterexample, roundtrip, oracle, model-based-testing, stateful-testing, rule-based-state-machine, metamorphic-testing, postcondition, invariant, idempotence, serialization, parser, normalizer, test-oracle, specification, test-review"
  requires: "code-reading, test-execution"
  example-task: "Our JSON codec and the order-book data structure only have a few hand-written example tests; add property-based tests that would actually catch bugs, and check whether the existing @given tests assert anything."
  resources: "references/property-patterns.md, references/background.md"
  status: "unverified"
  verified-by: "Hypothesis settings reference, libFuzzer options and Python resource module docs read 2026-12-12"
  not-checked: "deadline defaults of Hypothesis versions other than the current docs; fast-check and jqwik timeout options; Atheris flag names"
---
# Write property-based tests

Use when code should hold a rule for every valid input rather than a few examples: parse/serialize and encode/decode pairs (a config-format parser whose five unit tests pass while odd inputs crash it), normalizers, validators, comparators, numeric types, custom collections, caches, state machines, and rewrites that must match the old version. Also to assess whether existing property tests assert anything and to triage a shrunk failure. Inputs: the code, its documented contract, the property library already in the project. Output: per unit the property and why it is the strongest available, generator and domain, pinned edge cases, run settings per environment, resource limits, and a classified shrunk counterexample for failures. Code without an algebraic shape gets example tests; say so.

## Decision rules

- The value is in the property. Strength, weakest first: no crash, shape preserved, invariant, idempotence, postcondition, roundtrip, oracle, model. Invariants alone missed 5 of 8 planted bugs (Hughes, TFP 2019); use model, oracle or roundtrip first, metamorphic relations where no oracle exists.
- Roundtrip: `parse(serialize(x)) == x` is total; `serialize(parse(s)) == s` fails for non-canonical input without being a bug. Also test the error contract: malformed input raises the documented error, never another exception, never a hang.
- Avoid tautologies, reimplementations of the function, and vacuous filters. Put validity into the generator (bounded ranges, composed parts, dependent values from earlier draws), test that generated and shrunk values satisfy the validity invariant, and check the distribution (duplicates, empties, extremes) with event statistics.
- Pin known edge cases as explicit examples: empty, single, duplicates, zero, extremes, NaN, signed zero, lone surrogates, combining characters.
- Stateful code: command sequences against a model with preconditions, per-step postconditions and invariants (`RuleBasedStateMachine`, fast-check `commands`).
- A "crash" includes hangs and memory blowups. Hypothesis' per-example deadline (default 200 ms, `None` on detected CI) is the only detector of slow inputs, so if you disable it you must replace it with all of: generator size and depth bounds matching the largest accepted input, a wall-clock test timeout (and CI step timeout), and a memory cap (`RLIMIT_AS` or a container limit). Prefer a generous explicit deadline over `None` for deterministic code; add explicit adversarial-shape tests (deep nesting, long repeats) with their own time budget.
- For odd-input crashes in parsers add coverage-guided fuzzing (Atheris, Jazzer, cargo-fuzz, `go test -fuzz`) with caps: libFuzzer `-timeout` (default 1200 s, set seconds) and `-rss_limit_mb`, `-max_len`. Seed the corpus with the existing examples and anonymised real files, run briefly per pull request and long nightly, add every crash to the regression suite.
- Failures must reproduce: print seeds or blobs, keep the example database (`.hypothesis/`), promote every real counterexample to an explicit regression example before fixing.
- Classify each failure against the contract (external spec, types, docstrings, existing tests; name last): code bug, generator too broad (input outside a documented precondition), wrong property, or ambiguous spec for a maintainer.
- Budgets per environment: few examples locally, more in CI, large nightly; never suppress health checks to get green.

## Method

1. List units worth a property and note each contract; extract the pure core if I/O hides the shape.
2. Choose the strongest property, write valid generators, pin edge cases, test the error contract.
3. Set profiles per environment with the resource limits above.
4. Run against a deliberately broken version (flip a comparison, drop the last element, ignore a field) to prove the properties can fail.
5. Triage failures and add counterexamples as permanent examples.

Done when each unit has a named property at the strongest level its contract allows, valid generators with a checked distribution, pinned edge cases, error-path tests, resource limits that still fail on hangs and blowups, seeds preserved, evidence that planted bugs fail, and every failure classified.

## Boundaries

Worked properties, stateful machines, generator self-tests, settings and a review checklist: [property patterns](references/property-patterns.md); evidence and failure modes: [background](references/background.md). Flaky nondeterminism is stabilize-flaky-tests; enforcing invariants in production code is enforce-data-invariants; parallel-run races are prevent-database-race-conditions.
