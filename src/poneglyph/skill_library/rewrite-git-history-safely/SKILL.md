---
name: rewrite-git-history-safely
description: "Use this when a branch's published history must change: force-pushing after a rebase or amend, cleaning a shared branch, or removing a committed secret or large file from every commit. Gives the safe push (why --force-with-lease alone is defeated by background fetches and needs --force-if-includes, Git 2.30+, or an explicit expected commit), a backup before rewriting (git bundle), recovery of clobbered commits via reflog, the PR timeline or a colleague's clone, and the secret-removal order: revoke or rotate first, then git filter-repo --sensitive-data-removal (filter-repo 2.47+) instead of filter-branch, then handle pull-request refs, forks, caches and old clones."
metadata:
  version: "1.0.0"
  tags: "git-history, git, force-push, force-with-lease, force-if-includes, rebase, filter-repo, sensitive-data-removal, leaked-secret, reflog, git-bundle, history-rewrite"
  requires: "version-control"
  example-task: "A production API key was committed to our GitHub repo three weeks ago and several pull requests were merged since; remove it safely."
  resources: "references/background.md"
  status: "verified"
  verified-by: "git-push manual (--force-with-lease, --force-if-includes), GitHub Docs 'Removing sensitive data from a repository', git-filter-repo help (2.47 --sensitive-data-removal); lease-after-background-fetch clobber and --force-if-includes rejection reproduced with git 2.47.3, 2026-12-12; git-range-diff and git-fsck docs read 2026-12-12; blind paired evaluation 2026-12-12: 2 probes, with-skill 20/20 and 20/20 vs 18/20 and 20/20 without"
  not-checked: "GitLab and Bitbucket specific cleanup steps; BFG Repo-Cleaner"
---

# Rewrite git history safely

Inputs: the branch or repository, who else has pushed or cloned it, the hosting
service, and why history must change. Output: the rewritten refs, nothing of
anyone else's work lost, and for leaks a closed exposure, not just a clean log.

## Decision rules

| Situation | Do | Do not |
| --- | --- | --- |
| Update your own PR branch after rebase or amend | `git push --force-with-lease=<branch>:<sha you reviewed> --force-if-includes` (Git 2.30+); record the sha before rewriting | `--force`; bare `--force-with-lease` when an IDE or cron fetches in the background |
| Shared branch (main, release) | Do not rewrite; add a revert commit | rebase or reset a branch others build on |
| Secret in history | 1. revoke or rotate the secret now 2. then rewrite | treat the rewrite as the fix; the key is already exposed |
| File must vanish from all history | `git filter-repo --sensitive-data-removal --invert-paths --path <file>` on a fresh clone | `git filter-branch` (slow, error-prone, its manual warns against it) |
| Several stacked branches after a rebase | `git rebase --update-refs` (Git 2.38+) | rebasing each branch by hand |

- Before any rewrite: `git bundle create ../backup-$(date +%Y%m%d).bundle --all` and confirm with `git bundle verify`. Keep it private; it still contains what you are removing.
- Prove the result: `git range-diff <merge-base> <old-tip> <new-tip>`, e.g. `git range-diff main ORIG_HEAD HEAD` right after a rebase (`=` unchanged, `!` changed, `<` dropped, `>` added); `git log --all -p -S'<fragment>'` returns nothing after a leak cleanup (search for a fragment, never paste the full secret into a terminal or chat).

## Why bare --force-with-lease is not enough

Without an expected value, the lease compares against your remote-tracking ref.
A background `git fetch` updates that ref to include a colleague's new commit
you never saw, so the lease passes and the force push deletes their commit.
`--force-if-includes` additionally checks that the remote-tracking tip is in
your local reflog, so it rejects this case. Reproduced on Git 2.47.

## Recover a clobbered commit

1. `git reflog show origin/<branch>` in any clone that fetched before the push shows the old tip.
2. GitHub shows "force-pushed from <old> to <new>" in the PR timeline; `git fetch origin <old-sha>` usually still works until garbage collection.
3. The colleague's local branch still has it: they push it to a new branch, you cherry-pick.
4. Last resort, in a clone that had the commit: `git fsck --lost-found` writes unreachable commits to `.git/lost-found/commit/`; inspect them with `git log -1 --stat <sha>` (dangling commits are kept until garbage collection, about 2 weeks by default, and only while nothing prunes them).

## Removing a leaked secret (GitHub)

1. Revoke or rotate the credential; check its access logs for use.
2. Fresh clone, back up, run `git filter-repo --sensitive-data-removal` (needs 2.47+); also add every former path of a renamed file, or use `--replace-text` for a value inside other files.
3. `git push --force --mirror origin`; refs under `refs/pull/` are read-only and fail, which is expected.
4. Only if the data cannot be made harmless by rotation (personal data, a key you cannot revoke): open GitHub Support with the repository, the number of affected PRs and the `NOTE: First Changed Commit(s)` lines from filter-repo; never put the secret into the ticket.
5. Forks keep the commit; ask fork owners. Collaborators re-clone or rebase their branches onto the new history, never merge: one merge brings the old commits back.
6. Rewrites drop commit and tag signatures, re-sign if required; expect closed PRs to lose their diffs.

Details and command variants: [background](references/background.md).
