---
name: resolve-git-merge-conflicts-safely
description: "Use this when resolving merge or rebase conflicts in Git. Covers ours/theirs meaning flipping during rebase, diff3/zdiff3 conflict style, rerere for repeated conflicts, mergetool, checking out one side for whole files, lockfile conflicts, aborting safely, and verifying the result builds."
metadata:
  version: "1.0.1"
  tags: "git-merge-conflicts, rebase, rerere, zdiff3, mergetool, git, lockfiles"
  example-task: "During a rebase I took 'ours' for package-lock.json and lost upstream changes; I keep resolving the same conflicts on every rebase. How to do it right?"
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Resolve git merge conflicts safely

## Decision table

| Situation | Do |
| --- | --- |
| See the base version too | git config --global merge.conflictStyle zdiff3 |
| Take one side for a file | merge: --ours is current branch; rebase: --ours is upstream (being rebased onto), --theirs is your commit |
| Lockfiles | take the target branch version, then rerun the package manager to regenerate |
| Same conflicts again and again | git config rerere.enabled true |

## Commands and code

```bash
git config --global merge.conflictStyle zdiff3
git config --global rerere.enabled true
git checkout --theirs path/file   # during rebase: keep MY commit's version
git checkout origin/main -- package-lock.json && npm install && git add package-lock.json
git diff --name-only --diff-filter=U   # remaining conflicted files
git rebase --abort   # or git merge --abort, back to start
```

## Pitfalls

- Conflict markers committed by accident: after staging, check with git diff --cached --check (plain git diff --check misses staged files) before continuing.
- A clean textual merge can still be semantically broken; build and run tests after resolving.
- rerere replays resolutions silently; review with git rerere diff if something looks off.
- Resolving by deleting one side's code wholesale loses features; read both sides and the base.
