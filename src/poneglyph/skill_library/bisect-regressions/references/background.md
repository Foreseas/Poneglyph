# Bisect regressions: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when something worked at a known earlier point and is broken now, and
reading the current code or stack trace has not revealed why: a test that
started failing, a build that broke after a dependency update, a failure that
only happens on CI, a slowdown between releases, or a large input that crashes
the program. Inputs are a known-good state, a known-bad state, and a way to
build and check one candidate. Produce the smallest identified cause (one
commit, one package version, one config line, one environment variable, or a
minimal input), the mechanism by which it causes the failure, and the evidence
that confirmed it. If no good state is known, establish one before searching.

## Knowledge

Every "it broke and nobody knows why" problem has the same shape: an ordered
or unordered space of candidates between working and broken, and a predicate
that says whether a candidate shows the bug. Binary search needs about
log2(N) predicate runs, so 1,000 commits take about 10 runs and 10,000 take
about 14. The search itself is cheap; the predicate decides whether the
answer is right.

A bisect does not fail loudly when the predicate is wrong. A flaky predicate,
or one that reports "bad" for an unrelated failure such as a compile error in
a different module, silently steers the search to a confident, wrong
culprit. The predicate therefore has to be stable (same verdict on the same
state every time), specific (it detects this bug, for example by matching the
exact error, not merely any non-zero exit), fast (its time is multiplied by
the number of steps), and self-contained (no dependence on build artefacts,
caches, or data left by the previous candidate).

`git bisect run` reads the predicate's exit code: 0 means good, 1 to 127
except 125 means bad, 125 means "cannot test this commit, skip it", and
anything else, including 128 and above and the 255 produced by exit(-1),
aborts the whole session. Commits that cannot be judged (unrelated build
failures, missing migrations) must exit 125 rather than 1, or they are
misclassified. Skipping a commit adjacent to the culprit leaves git unable to
name a single first-bad commit, and it reports the remaining candidates
instead.

History is not always linear. By default bisect walks into merged branches,
whose intermediate commits may never have built on the mainline;
`--first-parent` searches only the merges on the main line and finds the
merge that introduced the bug, after which that branch can be bisected on
its own. The same machinery finds the commit that fixed something or made it
faster, using custom terms (for example `--term-old broken --term-new fixed`)
so "good" and "bad" do not get inverted by mistake.

Commits are only one axis. When the space is a set rather than a sequence,
such as config lines, the changed packages in a lockfile, the environment
variables present only on CI, or the lines of a crashing input, delta
debugging (Zeller and Hildebrandt's ddmin) repeatedly removes chunks and
keeps any smaller set that still reproduces. Its result is 1-minimal:
removing any single remaining unit makes the bug disappear. That is not the
globally smallest set, and when several units remain the bug needs them
together; the interaction is the finding, not noise.

A bisect result is a hypothesis. It shows where the behaviour changed, not
why, and a culprit whose diff has nothing to do with the symptom more often
means a bad predicate than a surprising cause.

## Method

1. Decide whether to bisect at all. If the stack trace or error already names
   the cause, or fewer than about five candidates are in range, read the
   diffs. Bisect when log2(space) times predicate time is less than the time
   needed to understand the change by reading.
2. Pick the axis from what changed between working and broken: time
   (commits), a dependency update (package set, then versions), configuration
   (config lines or flags), environment (variables, locale, timezone, CPU
   count, base image), or one triggering input. When several changed, search
   the cheapest axis first; when unsure, search commits, because the
   culprit's diff usually reveals which other axis mattered.
3. Pin the bounds. Confirm the good state really passes and the bad state
   really fails with the exact predicate you will use. If no good state is
   known, probe backwards with doubling distances (1, 2, 4, 8 ... commits or
   releases) until one passes; if even the oldest state fails, the cause is
   not in that history and another axis is needed.
4. Write the predicate as a script that builds the candidate, runs the
   narrowest check that shows the bug, matches the specific failure, and
   returns 0 for good, 1 for bad, and 125 for "cannot judge". Keep the script
   outside the repository (or untracked and ignored) so checkouts do not
   change or delete it, and clean caches and artefacts inside it.
5. Validate the predicate before searching: run it several times on the bad
   end and on the good end and require the same verdict every time. If it
   flaps, remove the nondeterminism first (seeds, clocks, ordering, network);
   if that is impossible, amplify it by running the check N times and
   reporting bad if it ever fails, and budget for the extra cost.
6. Run the search. For commits, `git bisect start <bad> <good>` (narrowed by
   pathspec or extra good commits when known), then `git bisect run
   <predicate>`. When older revisions need a temporary patch to build, apply
   it inside the predicate and undo it before exiting. For sets, run delta
   debugging over the candidate list. Recipes per axis are in
   [search recipes](search-recipes.md).
7. Clean up and keep the record. Save `git bisect log` before
   `git bisect reset`; if a step was mis-marked, edit the log and use
   `git bisect replay` instead of starting over. Always reset, so later work
   does not run on a detached, old tree.
8. Confirm the culprit: revert only that commit (or restore only that line,
   version, or variable) on the bad state and check that the bug disappears,
   then explain the causal mechanism from the diff. Report the culprit, the
   mechanism, the predicate used, and how it was confirmed, not just a hash.

## Boundaries and failure modes

Common failures are a predicate that fails for any reason and lands on an
unrelated build break, a flaky check that picks a random commit, marking
unbuildable commits bad instead of skipped, a test script inside the
working tree that changes as commits are checked out, stale build caches
that make every candidate look like the last one, bounds that were never
verified, searching into merged side branches that never built, a slow
end-to-end predicate when one focused test would do, and stopping at the
hash without reverting to confirm it.

Some regressions have no single culprit: a bug that needs two changes
together, a dependency that changed behaviour without a version change, data
or infrastructure that drifted outside the repository, or a failure caused
by test order (see the flaky-test skill for order-dependent tests).
Performance predicates need a threshold set well clear of measured
run-to-run noise. Bisecting does not fix the bug; the confirmed culprit is
the input to root-cause analysis and to a regression test that would have
caught it.

Completion means the good and bad ends were verified with a stable,
specific predicate, the search finished with one culprit or an explained set
of interacting units, the repository was reset to its original state, the
culprit was confirmed by reverting or restoring it, and the report names
the mechanism and the evidence.
