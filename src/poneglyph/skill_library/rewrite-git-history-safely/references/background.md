# Background: rewriting git history

## Sources

- git-push manual: `--force-with-lease` without an expected value protects the ref only against changes you have not fetched; background fetches defeat it. `--force-if-includes` (Git 2.30) verifies that updates from the remote-tracking ref were integrated locally before allowing the forced update. The explicit form `--force-with-lease=<ref>:<expect>` is safe without it.
- GitHub Docs, "Removing sensitive data from a repository": revoke or rotate first; use git-filter-repo with `--sensitive-data-removal` (version 2.47 or newer); copies remain in clones, forks, cached views and pull requests; `git push --force --mirror` fails for read-only `refs/pull/` refs; GitHub Support only helps where rotating the credential cannot remove the risk; history rewriting removes signatures.
- git-filter-branch manual: recommends git filter-repo instead.

## Reproduced behaviour (Git 2.47.3)

1. A pushes feat; B pushes a fix on top; A amends locally, runs `git fetch`, then `git push --force-with-lease`: the push succeeds and B's commit disappears from the remote.
2. Same steps with `--force-with-lease --force-if-includes`: the push is rejected ("remote changes, use git pull before pushing again").

## Command variants

```sh
# safe force push with an explicit expectation
old=$(git rev-parse origin/feature)          # what you reviewed
git push --force-with-lease=feature:"$old" origin feature

# make it the default for this repository
git config push.useForceIfIncludes true

# remove a file from all history (fresh clone, after rotating the secret)
git clone --mirror <url> repo.git && cd repo.git
git bundle create ../backup.bundle --all
git filter-repo --sensitive-data-removal --invert-paths --path config/.env
git push --force --mirror origin

# replace a value inside files instead of deleting the files
printf '%s\n' 'literal:OLD_VALUE==>REMOVED' > ../replacements.txt
git filter-repo --sensitive-data-removal --replace-text ../replacements.txt
```

Keep `replacements.txt` outside the repository and delete it afterwards; it holds the secret.

## Merge vs rebase on a team

- Rebase only commits nobody else has based work on (your unmerged PR branch).
- Fast-forward merges create no merge commit; `--no-ff` keeps the branch visible; squash merges lose the individual commits and make later rebases of dependent branches conflict (use `git rebase --onto`).
- Protect shared branches on the host (no force pushes, required reviews), so a rewrite there needs a deliberate exception.

## After a cleanup

- Old SHAs keep working on the host until garbage collection; links in issues and chats still show the content until Support purges it.
- CI caches, artifact stores, container images and package registries may contain the file too; search and purge them.
- Add a pre-commit or push-protection secret scanner so the same file cannot come back.
