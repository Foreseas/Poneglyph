---
name: manage-git-submodules-and-subtrees
description: "Use this when a repository includes another repository's code via submodules, subtrees or vendoring. Covers cloning with submodules, updating to new commits, detached HEAD in submodules, CI checkout settings, subtree split/merge as an alternative, and when a package manager is better."
metadata:
  version: "1.0.0"
  tags: "git-submodules, git-subtree, vendoring, monorepo, ci-checkout, git, dependencies"
  example-task: "Developers forget to update submodules, CI builds with stale submodule code, and someone committed work on a detached HEAD in a submodule. Fix the workflow or choose an alternative."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Manage git submodules and subtrees

## Decision table

| Situation | Do |
| --- | --- |
| Clone or switch branches | git clone --recurse-submodules; git config submodule.recurse true |
| Bump to newer upstream | cd sub && git fetch && git checkout <tag>; commit the new pointer in the parent |
| CI | actions/checkout with submodules: recursive (and a token for private ones) |
| Rarely updated shared code, contributors should not care | subtree or package manager instead |

## Commands and code

```bash
git submodule update --init --recursive
git config --global submodule.recurse true
git submodule update --remote libs/core   # follow configured branch
git -C libs/core switch -c fix-x   # before committing inside a submodule
git subtree add --prefix=libs/core https://github.com/acme/core.git v1.2.0 --squash
```

## Pitfalls

- Submodules check out a specific commit (detached HEAD); commits made there are easy to lose.
- Pushing the parent before the submodule commit leaves others with a missing reference.
- Relative URLs in .gitmodules help forks and different hosts.
- git pull alone does not update submodule working trees unless submodule.recurse is set.
