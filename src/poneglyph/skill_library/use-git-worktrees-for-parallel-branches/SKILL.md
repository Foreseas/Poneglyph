---
name: use-git-worktrees-for-parallel-branches
description: "use this when you need to work on several branches at the same time (hotfix while a feature is half-done, reviewing a PR, running long tests) without stashing or cloning again, using git worktree add/list/remove/prune. Not for monorepo sparse-checkout strategy."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "git, worktree, branching, developer-workflow, code-review"
  example-task: "Fix a production bug on main while a long feature-branch build keeps running in the original checkout."
---
# Use git worktrees for parallel branches

## When to use / not
- Use for local development with one repository and several active branches.
- Not for sparse checkout or partial clones.

## Steps
1. Create a sibling worktree on a new branch: git worktree add ../proj-hotfix -b hotfix/123 origin/main.
2. Review a PR without touching your work: git fetch origin pull/42/head:pr-42 && git worktree add ../proj-pr42 pr-42.
3. Know the rule: one branch can be checked out in only one worktree at a time; use --detach for throwaway checks.
4. Each worktree needs its own dependency install and build output (node_modules, .venv, target), but shares objects and refs.
5. Before removing, check and back up any ignored local files (`.env`, local configs, scratch artifacts)—`git worktree remove ../proj-hotfix` refuses on modified/untracked files, **but a clean worktree still deletes ignored files even without `--force`**; add `--force` only after verifying nothing needed remains.
6. Run git worktree list regularly and git worktree prune after deleting folders manually.

## Pitfalls
- Deleting the folder with rm -rf: stale entries keep the branch "checked out" until prune.
- Putting worktrees inside the main repo directory: tools and globs index them twice.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
