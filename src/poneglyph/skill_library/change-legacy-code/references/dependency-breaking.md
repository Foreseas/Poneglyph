# Dependency breaking and characterization recipes

Open this when a specific blocker stops the code from running in a harness or
stops a test from seeing what it computed, or when choosing inputs and
checking the strength of a characterization suite.

## Blocker to move

Every move below is applied before tests exist, so it must be mechanical:
keep public signatures, let the compiler or an automated refactoring find the
affected sites, and change nothing else in the same step.

| Blocker | Kind | Least invasive move | Shape |
|---|---|---|---|
| Constructor creates a DB client, HTTP client or file handle | separation | Parameterize Constructor with production default | `def __init__(self, db=None): self.db = connect() if db is None else db` |
| Method creates its collaborator with `new` inside the body | separation | Extract and Override Factory Method | `protected Mailer makeMailer()`; test subclass returns a fake |
| Collaborator is a concrete class with heavy setup | separation | Extract Interface (should not change behavior; check explicit implementations, overload resolution and DI bindings) | `interface Ledger`; class implements it; tests pass a fake |
| Static call (`TaxTable.rate()`) used everywhere | separation / sensing | Introduce Instance Delegator, or wrap the static behind an injected object | instance `rate()` delegates to the static; callers move gradually |
| Singleton reached through `getInstance()` | separation | Add a test-only setter to replace the instance, reset in a finally/teardown (not safe with parallel tests: isolate them) | `Config.setForTesting(fake)`; document it as a seam |
| Parameter type is unconstructible (framework request, session) | separation | Adapt Parameter: depend on a narrow interface you own | `RequestValues` wrapping only the getters the code uses |
| Monster method full of locals | separation | Break Out Method Object: locals become fields of a new class | `new RateCalculation(order, rates).run()` |
| Result is written to DB, socket or log; method returns void | sensing | Extract and Override Call or Getter; or inject a recorder | test subclass captures arguments of `writeRow(...)` |
| Wall clock, randomness, environment, locale | separation / sensing | Seam at the source: inject `now()`, a seeded RNG, a config reader | freeze time and seed per test |
| Dangerous side effect in the middle of logic (charge, email) | separation | Subclass and Override Method to stub just that call | `protected void sendInvoice()` overridden to record |
| Global function in a dynamic language | separation | Import seam (`monkeypatch`, `jest.mock`) at the module that uses it | patch `billing.send_email`, not `mailer.send_email` |
| No seam visible at all | either | Extract Method around the troublesome lines with an automated refactoring, then apply a move to the new method | the extracted method becomes the overridable seam |

Prefer constructor and method parameters over subclass tricks when the
language allows, because they leave a better design behind. Prefer object
seams over module patching when tests should survive file moves.

## Choosing inputs

- One input per branch arm in the blast radius; read the conditions in the
  code rather than guessing.
- For each comparison, the values on both sides of the boundary (`> 730` needs
  730 and 731), plus zero, negative, empty, null, maximum.
- Values that trigger later branches through earlier updates (a quality of 49
  that becomes 50 after an increment and then hits a cap).
- Error paths: exceptions from collaborators, missing records, malformed data.
- Recorded production inputs or a sample of real files, anonymized, when the
  input space is too large to reason about by hand.

## Approval and golden-master tests

- Redact credentials, personal data and payment data before writing approved files, diffs or CI logs.
- Render the whole output to a stable text form (one line per item, sorted
  where order is not part of the behavior) and store it as the approved file.
- Combination approvals run the cross product of a few values per parameter
  and print each combination with its result, so a diff points at the exact
  input whose output changed.
- Fix or scrub volatile data before comparing: inject the clock and id
  generator, sort unordered collections, replace machine paths. Scrubbing must
  not hide fields the change could affect.
- Read the first approved output like code; it is the specification from now
  on. Never re-approve a changed output without reading the diff and naming
  the requested change that explains it.

## Checking that the net catches changes

1. Run with branch coverage restricted to the files you will touch; add
   inputs until every branch you will change is executed.
2. Mutate the code under change: invert a comparison, change `>` to `>=`, drop
   a statement, change a constant, return early. A mutation tool (PIT,
   Stryker, mutmut, cargo-mutants) can do this systematically on just these
   files.
3. Each mutation should turn at least one test red. Investigate every survivor and classify it: equivalent mutant (no observable difference, document and ignore) or a missing
   input (the mutated line never influenced an asserted value) or a missing
   assertion (the effect is not sensed).
4. Revert every mutation and confirm the suite is green on the original code.

## Commit sequence for a typical change

1. Dependency breaks only (mechanical, signatures preserved). Green. Capture an output baseline on representative inputs before this step when the code can run at all.
2. Characterization and approval tests added. Green.
3. Structure-only refactorings in small steps, each green, each its own commit
   or a short series.
4. New test for the new behavior (red), behavior change (green), with only the
   pins the change is meant to alter updated in the same commit.
5. Optional: replace golden masters with focused unit tests now that the
   structure allows it.

## Mikado graph for a large restructuring

- Write the goal as the root node. Try it directly.
- Record each compile error or failing test as a prerequisite node, choosing a
  simple resolution rather than fixing it in place, then revert to green.
- Repeat on prerequisites until a node can be done without breaking anything;
  that is a true leaf. Implement and commit leaves one at a time, ticking them
  off; their parents become leaves.
- Never keep a half-broken working tree to "finish later"; reverting is what
  keeps every commit releasable.
