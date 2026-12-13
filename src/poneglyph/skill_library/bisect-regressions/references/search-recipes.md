# Search recipes

All predicates use the `git bisect run` polarity: exit 0 means the bug is
absent, a non-zero code from 1 to 127 except 125 means it is present, and 125
means the candidate cannot be judged. Codes of 128 or more abort a git bisect.

## Predicate template for commits

```bash
#!/usr/bin/env bash
# Keep this file outside the repository.
make clean >/dev/null 2>&1
make build >/dev/null 2>&1 || exit 125          # unrelated breakage: skip
./run-one-test 2>&1 | grep -q 'ExportError: missing column' && exit 1
exit 0
```

Match the specific error. A bare "test failed" verdict will also fire on
unrelated failures and walk the search to the wrong commit.

## Validating the predicate

Run it at least five times on each end before searching. Every run on the bad
end must say bad and every run on the good end must say good. Estimate cost
as runs times log2(space): a 20-second predicate over 4,000 commits is about
12 runs and 4 minutes; a 5-minute predicate is about an hour, so narrow the
check first.

## Amplifying a flaky predicate

If the failure appears with probability p per run and cannot be made
deterministic, run it N times and report bad if any run fails. The chance of
catching a bad candidate is about 1 - (1 - p)^N; with p = 0.2 and N = 20 that
is about 99%. A false good is still possible, so confirm the final culprit by
reverting it, and multiply the time budget by N.

## No known-good point

Probe backwards at doubling distances (HEAD~1, ~2, ~4, ~8 ...) or older
releases until the predicate passes. The first passing point is the good
bound and the previous probe is a verified bad bound. If the oldest reachable
state still fails, the cause lies outside this history.

## Broken intermediate commits and merges

Exit 125 for commits that cannot be built. If git ends with several skipped
candidates around the culprit, test those by hand or with a temporary patch.
Use `git bisect start --first-parent` to search only mainline merges when
merged branches contain unbuildable work, then bisect inside the identified
merge's branch.

## Temporary patches on old revisions

When old commits need a fix that newer ones already have (a toolchain change,
a broken dependency URL), apply it inside the predicate with
`git cherry-pick --no-commit <fix>` or a patch file, run the test, store the
status, then `git reset --hard` before exiting so the next checkout is clean.
Exit 125 if the patch does not apply.

## Searching for a fix or a speed-up

Start with custom terms so the meaning stays clear, for example
`git bisect start --term-old slow --term-new fast`, then mark with those
words. For a continuous metric, measure the noise first, take the best of
several runs, and set the threshold several standard deviations from both
ends.

## Dependency updates

First find which package: list the changed `name@version` pairs from the
lockfile diff and reduce that set with delta debugging, using a predicate
that installs exactly the listed upgrades on top of the old lockfile. Then
find which version: binary search that package's release list, exiting 125
when a version will not install. If the dependency's source is available,
bisecting inside its repository gives the exact upstream commit.

## CI-only failures

Dump sorted environments from both places, take the variables that differ,
and reduce that set with a predicate that applies the candidate variables and
runs the check. Also compare locale, timezone, CPU count, file-system case
sensitivity, and the container base image.

## Inputs and config files (delta debugging)

ddmin splits the candidate set into chunks, tries each chunk and each
complement, keeps any smaller set that still reproduces, and doubles the
granularity when nothing smaller reproduces. Before reducing, check that the
full input reproduces and an empty input does not; that catches an inverted
predicate. Reformat structured input so that one element sits on one line
(for example pretty-printed JSON) so removals stay syntactically valid, and
treat parse errors as "bug absent" explicitly. For source code, a
syntax-aware reducer such as C-Reduce, C-Vise, or a hierarchical delta
debugger wastes fewer probes.

## Reading the result

A 1-minimal result can still contain several units; the bug needs them
together. Different runs can produce different valid 1-minimal results, and
re-running the reducer on its own output sometimes shrinks it further.

## Sources

- git-bisect documentation (git-scm.com/docs/git-bisect): exit-code contract,
  skip semantics, `--first-parent`, custom terms, log and replay, temporary
  patches inside run scripts.
- lkc-studio/claude-skill-bisect: predicate validation before searching,
  axis selection, amplification of flaky predicates, ddmin recipes for
  dependencies, environment, and test order.
- Zeller and Hildebrandt, "Simplifying and Isolating Failure-Inducing Input"
  (IEEE TSE 2002): the ddmin algorithm and 1-minimality.
