# Background, evidence and failure modes

Use when code should be tested against a rule that holds for every valid
input rather than a few hand-picked examples: encode/decode and
serialize/parse pairs, normalizers and formatters, validators, comparators
and sorting, numeric types, custom collections, caches, state machines, and
any rewrite that must behave like the version it replaces. Also use to assess
whether existing property tests assert anything, and to triage a failure a
generator has shrunk. Inputs are the code under test, its documented
contract (spec, types, docstrings, existing tests), and the property library
already in the project, if any. Produce, per unit, the property chosen and
why it is the strongest available, the generator and its domain, pinned
edge cases, run settings per environment, and for failures a classification
with the shrunk input. Code with no algebraic shape gets example tests;
saying so is a valid outcome.

## Knowledge

A property test has three parts: a generator for the input domain, a
property that must hold for every generated value, and a shrinker that
reduces a failing input to a minimal counterexample. Its value comes from
the property. The generator only decides which part of the domain gets
explored, and the shrinker decides how readable the failure is.

Choose properties by how much they constrain the code. A rough strength
order, weakest first: no crash, type or shape preserved, invariant
preserved, idempotence, postcondition, roundtrip or oracle or model. John
Hughes' "How to Specify It!" (TFP 2019) compared five styles on a binary
search tree with eight planted bugs: validity (invariant) properties missed
five of the eight, while every bug was caught by at least one postcondition,
at least one metamorphic property and at least one model-based property.
Model-based properties together form a complete specification of the API.
Invariants are still worth having, because other properties rely on
generated values being valid, but they are not enough on their own.

The common property shapes:

- Roundtrip or inverse: `decode(encode(x)) == x`. Check which direction is
  total; `encode(decode(s)) == s` usually fails for non-canonical input and
  that is not a bug.
- Oracle: compare with a slow but obviously correct reference, the old
  implementation during a rewrite, or another library. A test that
  recomputes the function with the same expression is not an oracle.
- Model-based: map the real state to a simple model (a sorted list, a dict,
  a counter) and check each operation against the same operation on the
  model, `abstract(op(s)) == model_op(abstract(s))`.
- Postcondition: a fact that must be true after one call, for example "after
  `insert(k, v)`, `find(k)` returns `v` and every other key is unchanged".
- Metamorphic: how changing the input changes the output, without knowing
  the output; `search(q, docs + [unrelated])` contains `search(q, docs)`,
  sorting a permutation gives the same result, scaling inputs scales a
  total. Useful when no oracle exists. Individually weak, strong in
  combination.
- Idempotence and commutativity: `f(f(x)) == f(x)` for normalizers;
  order-independence for merges, set operations and event folds.
- Easy to verify: `is_sorted(sort(xs))` and same multiset; a checker that is
  far simpler than the algorithm.
- Determinism: `f(x) == f(x)` is meaningless for a pure function but a real
  property for serializers over hash maps or sets, anything depending on
  iteration order, hashing, time or randomness.

A property test can pass forever while asserting nothing. Tautology: the
assertion is true regardless of the implementation (`r == r`). Reimplementation:
the assertion recomputes the function (`add(a, b) == a + b`), so it shares
every bug. Vacuity: filters reject almost every input, or contradict each
other, so few or zero cases run; a filter like `assume(x == 42)` is an
example test in disguise. Hypothesis eventually raises a health-check error
for exhausted filters, but a suite that passes with warnings in CI hides it.

Put validity into the generator, not into filters. Generate in-range values
directly (bounded integers, alphabets, sizes), build compound values from
parts, and derive dependent fields from earlier draws (`composite`,
`flatmap`, `chain`) instead of generating independently and discarding.
Generated values must satisfy the same invariants that real values do, and
so must shrunk values; Hughes recommends testing the generator and the
shrinker themselves with the validity property, because an invalid
generated value makes unrelated properties fail for the wrong reason. Check
the distribution, not only the count: a list generator that rarely produces
duplicates never exercises the duplicate-key path. Label or collect
statistics on interesting cases (QuickCheck `label` and `cover`,
Hypothesis `event()` with `--hypothesis-show-statistics`, fast-check
`statistics`) and require a minimum share where it matters.

Pin the edge cases you already know with explicit examples so they run on
every execution and document intent: empty, single element, all duplicates,
zero, negative, maximum and minimum representable values, NaN and signed
zero for floats, denormals, lone surrogates and combining characters for
text. These are the inputs people do not write by hand and generators find
only sometimes.

Stateful systems are tested with command sequences. The framework
generates a random sequence of operations, each with a precondition, runs
them against the real system and a model, checks a postcondition after each
step and invariants throughout, and shrinks the whole sequence to the
shortest failing one. Hypothesis `RuleBasedStateMachine` (rules,
`precondition`, `invariant`, `Bundle` for values produced by earlier steps),
fast-check `commands` with `modelRun`, jqwik actions and Erlang/Haskell
QuickCheck state machines implement this. Running two command sequences in
parallel and checking that the result matches some sequential order
(linearizability) extends it to concurrency, but needs repeatable schedules
to shrink well.

A failure means one of three things, and they need different responses.
The code violates a documented guarantee, the property asserted something
the code never promised, or the spec never decided this edge. Ground the
shrunk input against the contract in descending authority: an external
spec or RFC, types, docstrings, existing tests, and only last the function
name. An input outside a documented precondition is a generator bug, not a
code bug. Language contracts need no grounding: in Python `a == b` must
imply `hash(a) == hash(b)`, and a comparator must be a total order.

Failures must reproduce. Record the seed or the failing example, keep the
example database between runs (Hypothesis stores failures under
`.hypothesis/` and replays them first), and promote every real
counterexample to an explicit example or a regular regression test before
fixing it. Default budgets are wrong at both ends: few examples while
iterating, more in CI, a large run nightly. A per-example deadline (Hypothesis
default 200 ms locally, `None` when it detects CI) turns slow runners into
flaky failures, but it is also the only thing that notices an input that
makes the code slow. Never just disable it: pair `deadline=None` with
replacement limits (see the next section).

### Resource limits when the deadline is off

Inputs that "crash" the code include inputs that hang it or exhaust memory
(deep nesting, huge repeats, quadratic or exponential parsing). Disabling
the deadline removes the detector, so replace it:

- Bound the generators: maximum size, depth and repeat counts that match
  the largest input the product accepts (`max_size`, bounded recursion);
  a separate, small, explicit set of adversarial shapes (deep nesting, one
  million repeated tokens) in ordinary example tests with their own limit.
- Put a wall-clock limit on the whole test and on each worker (a test timeout
  such as pytest-timeout, or the CI step timeout), so a hang fails instead
  of stalling the job; keep a generous per-example deadline (for example
  2 seconds against a 20 ms typical case) where the code is deterministic
  instead of `None`, or time the call yourself and assert a budget on
  adversarial inputs.
- Cap memory: an address-space limit for the test process (`resource.setrlimit(
  RLIMIT_AS, ...)` on Linux) or a container limit, so a blowup raises
  `MemoryError` or kills the worker visibly.
- For coverage-guided fuzzing (libFuzzer, Atheris, Jazzer, Go fuzzing) set
  the same caps: libFuzzer's `-timeout` (default 1200 s, too long for a parser;
  use a few seconds) and `-rss_limit_mb` (default 2048) treat a slow or
  memory-hungry input as a failure, and `-max_len` bounds the input size.
  Run short on every pull request and long nightly, keep the corpus seeded
  with your examples and real (anonymised) files, and add every crash to the
  regression suite.


Worked properties for a codec, a normalizer and a key-value store, a
stateful machine in Hypothesis and fast-check, generator self-tests,
distribution checks and a review checklist with severities are in
[property patterns](property-patterns.md). Read it when writing
the tests or reviewing an existing suite.

## Method

1. List the units worth a property: pairs of inverse functions, normalizers,
   validators, comparators, pure algorithms, data structures and stateful
   components. Note the documented contract for each.
2. If the shape is hidden behind I/O, string building or in-place mutation,
   extract the pure core so a property has something to assert; if none
   exists, write example tests and say why.
3. For each unit pick the strongest property it supports: model or oracle
   first, then roundtrip, postconditions, metamorphic relations, and
   invariants as a supporting check. Avoid tautologies and reimplementations.
4. Write generators that produce only valid inputs, with dependent values
   derived from earlier draws. Test that generated and shrunk values satisfy
   the validity invariant, and measure the distribution of interesting
   cases.
5. Pin known edge cases as explicit examples and test the error contract
   (malformed input raises the documented error, never a different
   exception or a hang).
6. For stateful components, define the model, commands with preconditions,
   per-step postconditions and global invariants, and let the framework
   shrink sequences.
7. Set budgets per environment, keep the failure database, and make seeds
   visible in CI output. If a per-example deadline is disabled for slow
   work, replace it with bounded generators, a wall-clock test timeout and a
   memory cap, so a hang or blowup still fails the run.
8. Run the suite against a deliberately broken version (flip a comparison,
   drop the last element, ignore a field) to confirm the properties fail.
9. Triage every failure: code bug with shrunk input and quoted contract,
   generator too broad, wrong property, or ambiguous spec for a maintainer
   decision. Add the counterexample as a permanent example.

## Boundaries and failure modes

Common failures are properties that restate the implementation, filters
that discard nearly every input, generators that never reach the
interesting region, invalid generated or shrunk values blamed on the code,
checking only length or type where order and content are checkable,
roundtrips asserted in the non-total direction, float equality without a
tolerance, assertions on hash-map iteration order, default deadlines that
flake on slow CI, lost seeds that make a failure unreproducible, and
counterexamples fixed without being added as regression examples. Adding a
property library to a project that has none is a dependency decision for
the maintainers; propose it with the concrete property it would enable.

Coverage-guided fuzzing of binaries, mutation-testing campaigns and formal
proofs are different tools. Making a nondeterministic test stable belongs to
the flaky-test skill. Enforcing the invariant at the right layer of the
production code belongs to the data-invariants skill. Concurrency bugs found
by parallel command runs are diagnosed with the race-condition skill.
Locating which commit introduced a property failure belongs to the
regression-bisection skill.

Completion means each chosen unit has a named property at the strongest
level its contract allows, generators that produce valid values with a
checked distribution, pinned edge cases and error-path tests, stateful
components covered by command sequences against a model, environment
budgets and preserved seeds, evidence that the properties fail on a planted
bug, and every failure classified with its shrunk input.
