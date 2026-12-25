---
name: bisect-regressions
description: "Find the change that introduced a regression and prove it: define a reliable predicate, search commits, dependency versions, config or data with git bisect run or a manual binary search, and confirm by reverting on top of the broken version. Use when something worked in an older release and fails now, a performance number got worse, or a dependency upgrade broke behaviour. Gives the rules models usually miss: git bisect run exit codes (125 skip, above 127 aborts), --first-parent for merge-heavy history, custom terms for performance, lockfile and build-cache drift between commits, flaky predicates that need repeated runs, a separate worktree instead of git clean on your checkout."
metadata:
  version: "1.0.2"
  tags: "bisect, git-bisect, regression, binary-search, delta-debugging, ddmin, minimal-reproduction, test-case-reduction, which-commit-broke, it-used-to-work, dependency-upgrade, lockfile, ci-only-failure, performance-regression, debugging, git-bisect, bisect-run, first-parent, bisect-terms, git-worktree"
  requires: "code-reading, test-execution, version-control"
  example-task: "The export endpoint worked in v2.3 and returns a 500 on main, about 600 commits later; find which change broke it and prove it."
  resources: "references/search-recipes.md, references/background.md"
  status: "verified"
  verified-by: "compared exit codes, skip, custom terms, log and replay and first-parent search with the git-bisect manual and the Git 2.29 release notes and ran them on Git 2.54, including a separate worktree; 1-minimality with Zeller and Hildebrandt 2002; predicate checks with lkc-studio/claude-skill-bisect"
  sources-checked: "2026-12-25"
  basis: "previous library text (git bisect run exit-code semantics)"
  not-checked: "behaviour in git versions older than 2.29; the recipes for dependencies, CI environments and input reduction were not executed"
---

# Bisect regressions

Inputs: a known good and a known bad version, a way to build and run each,
and a symptom that can be checked automatically. Output: the first bad
change, the predicate used, evidence (bisect log, revert test), and the
fix or owner.

## Decision rules

- The predicate decides everything: script it, make it deterministic, and test it on the known good and bad versions before searching. Flaky symptom: run it N times per commit and call bad only above a threshold.
- `git bisect run` exit codes: 0 good, 1 to 127 bad except 125, 125 skip (cannot test), anything above 127 aborts the session. Build failures unrelated to the bug must exit 125, not 1.
- Merge-heavy history: `git bisect start --first-parent` (Git 2.29+) searches only mainline merges, then bisect inside the culprit branch if needed.
- Performance or behaviour changes that are not "broken": `git bisect start --term-old=fast --term-new=slow` so the vocabulary matches, and compare against a measured threshold with margin.
- Dependencies drift between commits: install from each commit's lockfile (`npm ci`, `pip install -r` pinned, `bundle install`), clear build caches that key on paths only, and rebuild generated code; otherwise you test today's dependencies on old code.
- Skipping a commit next to the culprit leaves a range, not an answer; fix the build in a temporary branch or narrow manually.
- Run the search in a separate worktree (`git worktree add ../bisect <bad>`) so `git clean -fdx` and checkouts never touch your working copy.
- Not every regression lives in commits: binary search dependency versions (lockfile entries), config keys, feature flags, data subsets or input size the same way.
- Confirm: revert the found commit on top of the bad version and show the predicate passes; the commit that the search names can be a symptom carrier (it exposed an older bug).
- Save `git bisect log` with the result; `git bisect replay` reproduces it.

## Method

1. Pin good and bad; write the predicate script; verify it on both ends twice.
2. Start bisect in a worktree, with `--first-parent` or custom terms where they fit; `git bisect run ./predicate.sh`.
3. Handle skips and flakes; narrow manually if a range remains.
4. Confirm with a revert on the bad version; read the diff for the mechanism.
5. Report the commit, mechanism, log, and the regression test that now guards it.

Recipes for non-git searches: [search recipes](references/search-recipes.md).
Background: [background](references/background.md).

## Boundaries

Flaky predicates: stabilize flaky tests skill. Fixing untested code found by
the search: change legacy code skill. Done when the first bad change is
named, confirmed by revert, and guarded by a test.
