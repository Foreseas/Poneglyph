# Change legacy code: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when code must change and it has no tests, or tests too weak to notice a
behavior change: a bug fix or feature in an untested module, a refactor of a
monster method or god class, replacing a dependency deep inside old code, or
reviewing a change to such code that mixes cleanup with new behavior. Inputs
are the requested change, the code around it, how it is built and run, who
consumes its output (callers, jobs, reports, files, other services), and what
time is available. Produce the change points and test points, the minimal
dependency breaks, a pinned characterization suite whose strength has been
checked, and a sequence of small commits that are each either structure-only
or behavior-only with the suite green between them.

## Knowledge

Legacy code, in Michael Feathers' sense, is code without tests: without them
nobody can tell whether an edit preserved behavior. The dilemma is that adding
tests usually needs code changes, and code changes need tests. The way out is
a fixed order: identify change points, find test points, break dependencies,
write tests, then change and refactor. Edits made before tests exist are
restricted to mechanical, signature-preserving moves that a compiler, type
checker or automated refactoring tool can verify.

In legacy code the current behavior is the specification. Callers, cron jobs,
spreadsheets and customers may depend on quirks, including outright bugs. A
characterization test records what the code does now, not what the comments,
the ticket or anyone's memory say it should do. The recipe is to call the code
in a harness, assert a value known to be wrong, read the actual value from the
failure, and pin it. A bug discovered this way is pinned with a comment and a
ticket and fixed later as its own deliberate behavior change, because silently
fixing it during a refactor breaks whoever relied on it and hides the change
inside a commit that claims to change nothing.

Test points are rarely the change points. Effects travel through return
values, mutated arguments, fields, globals, files, databases and messages. An
effect sketch, one node per method or variable and one arrow per "can affect",
traced forward from each change point, turns "what could this break" into a
finite list. A pinch point is a narrowing in that sketch where a few tests
observe everything upstream; an interception point is any place a test can
detect the effect, and it should be as close to the change as the harness
allows. Writing tests at a pinch point gives the widest net for the least
dependency breaking.

Dependencies are broken for two reasons: separation, when the code cannot be
constructed or run in a harness at all, and sensing, when it runs but its
result disappears into a database, socket, log or void return. A seam is a
place where behavior can be altered without editing that place; its enabling
point is where the test decides which behavior runs. Object seams (an
overridable call, an interface, a constructor parameter) are the default.
Link and import seams (module patching, swapping a library at build or load
time) are cheap in dynamic languages but couple tests to file layout.
Preprocessor seams are the bluntest and come last. A seam whose enabling point
the test cannot reach is not a seam. Hard-wired construction, statics,
singletons, the wall clock, randomness, environment reads and I/O inside
constructors are where seams are missing.

A net is only as good as the changes it detects. Branch coverage of the code
about to change shows which branches the inputs never reach; for complex
output an approval or golden-master test captures the whole output, and
combination approvals run the cross product of a few boundary values per
input. Coverage still does not show that assertions would notice a change, so
mutate the code under change by hand or with a mutation tool and confirm
that the suite fails; every surviving mutant in the blast radius is a missing
input or a missing assertion. Volatile output (timestamps, ids, ordering,
machine paths) must be fixed at a seam or scrubbed before comparison, or the
net pins noise and gets ignored.

When a harness cannot be built today, new logic still need not be untested.
Sprout Method or Sprout Class writes the new behavior as fresh test-driven
code and calls it from one line in the legacy host. Wrap Method renames the
old method aside and recreates the original name as a wrapper that adds
behavior before or after it; Wrap Class does the same as a decorator for
several call sites. The host stays untested, so sprouts are debt: the next
change to the same place should pay for the host's tests.

Larger restructurings fail when attempted in one move. The Mikado method
tries the goal naively, writes down each breakage as a prerequisite, reverts
to green, and repeats on the prerequisites until a true leaf can be done
without breaking anything; leaves are then implemented and committed one at a
time while the graph shrinks. Replacing a dependency used in many places
goes through branch by abstraction: introduce an abstraction over the old
implementation, move callers onto it, add the new implementation behind it,
switch and delete the old one, each step releasable. When a rewritten
computation must match the old one on real inputs, a parallel run (as in
GitHub's Scientist) executes both, returns the old result, records
mismatches, and is only safe for candidates without side effects.

## Method

1. State the change in one sentence and classify it: behavior change, bug
   fix, or structure only. Plan to ship structure and behavior separately.
2. Identify change points, then draw a quick effect sketch forward from each
   to everything a caller or consumer can observe. Pick test points at pinch
   points as close to the change as a harness can reach.
3. Try to construct and run the code at the test point. For each blocker,
   name it (separation or sensing) and apply the least invasive move from
   [the dependency-breaking table](dependency-breaking.md):
   constructor or method parameter with the production default, extract
   interface, extract and override a factory or getter, instance delegator for
   statics, adapt parameter for unconstructible framework types, break out
   method object for monster methods. Preserve signatures, lean on the
   compiler or automated refactorings, and change nothing else. If the area
   truly cannot be harnessed now, sprout or wrap instead and record the debt.
4. Characterize. Choose inputs from the code itself: each branch condition,
   its boundaries (the value on each side of every comparison), empty and
   null inputs, error paths, and recorded production inputs where available.
   Probe with a wrong assertion, pin the observed value, and use approval or
   golden-master tests for large outputs with volatile fields fixed or
   scrubbed. Pin suspected bugs with a comment and a ticket.
5. Check the net. Measure branch coverage of the code you will touch and add
   inputs until every branch you will change runs. Then introduce mutations
   in that code (flip a comparison, drop a statement, change a constant) and
   confirm a test fails for each; add inputs or assertions for survivors.
   Revert all mutations and confirm green.
6. Restructure under the net if the change needs it ("make the change easy,
   then make the easy change"): small automated refactorings, suite green after
   each, committed as structure-only. For a large restructuring, keep a
   Mikado graph and revert anything that is not a true leaf.
7. Make the behavior change as a separate commit. Write a normal test for the
   new behavior first, and update only the characterization assertions the
   change is meant to alter; any other failing pin is an unintended change to
   investigate, not an expectation to re-record.
8. Leave the area better covered than you found it: keep the pins that still
   describe wanted behavior, replace golden masters with focused tests where
   the structure now allows, and note remaining sprout debt.

## Boundaries and failure modes

Common failures are refactoring and changing behavior in one commit, so a
failure cannot be attributed; writing "should" tests from imagined specs and
then "fixing" load-bearing behavior; silently correcting bugs found while
characterizing; invasive cleanup before any test exists; mocking everything,
so tests pin the implementation and break on every refactor; re-approving a
changed golden master without reading the diff; snapshots full of timestamps,
random ids or unordered collections that fail spuriously and get ignored;
trusting line coverage while mutants survive in the changed branches;
characterizing the whole system instead of the blast radius, or only the
change point while effects leak elsewhere; patching module internals until
tests depend on file layout; endless sprouting with no payback; long-lived
branches for big restructurings instead of a Mikado graph of small commits;
parallel runs of candidates that write data or send messages; and proposing a
big-bang rewrite because the code is hard to test.

Writing tests for new code test-first is ordinary practice and needs no seam
work. Generating many inputs from properties belongs to the property-based
testing skill, nondeterministic tests to the flaky-test skill, finding which
commit introduced a regression to the bisection skill, and changing database
schemas under live traffic to the live-schema-migration skill. Replacing a
whole system service by service (strangler fig, data migration, cutover
planning) is an architecture task beyond this skill.

Completion means the change points, test points and effect sketch are written
down; every dependency break was mechanical and signature-preserving;
characterization tests pin the current behavior of every branch in the blast
radius with volatile output controlled; coverage and mutation checks show the
net catches changes there; structure-only and behavior-only commits are
separate with the suite green between them; the only pins that changed are
the ones the requested behavior change explains; and known bugs and sprout
debt are recorded.
