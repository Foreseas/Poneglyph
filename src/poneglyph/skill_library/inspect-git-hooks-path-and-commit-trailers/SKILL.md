---
name: inspect-git-hooks-path-and-commit-trailers
description: "use this when Git commits created in CI runners, cloud sandboxes, or managed workstations unexpectedly acquire Co-authored-by, Signed-off-by, or custom trailers despite clean commit flags, and you need to trace core.hooksPath and global Git config safely. Not for writing Git commit messages from scratch."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, git, hooks, commit-trailers, ci-cd, debugging"
  example-task: "A CI build environment keeps appending an unexpected Co-authored-by trailer to every commit even without --trailer flags; diagnose which hook injects it."
---
# Inspect Git core.hooksPath and unexpected commit trailers

## When to use / not
- Use when commit messages or trailers differ from what your `git commit -m` command specified.
- Not for general commit-message style conventions (see write-clear-git-commit-messages) or bypassing mandatory security hooks without authorization.

## Steps
1. Inspect **only the hook and trailer config keys** with provenance (avoid dumping your entire Git config, which may contain credentials/URLs): run `git config --show-origin --get-all core.hooksPath`, `git rev-parse --git-path hooks`, and targeted lookups for `commit.template` and `trailer.*`, redacting any sensitive paths before sharing.
2. Remember that **`core.hooksPath` overrides `.git/hooks/`** completely: if a managed VM or container sets a global `core.hooksPath`, local repo hooks are skipped and external scripts run instead.
3. Inspect the active **`prepare-commit-msg`** and **`commit-msg`** scripts inside the resolved hooks directory to see exactly what appends `Co-authored-by`, `Signed-off-by`, or tracking trailers.
4. Verify the actual recorded commit message immediately after committing with `git log -1 --format='%h%n%B'` (never assume `-m` output equals final commit metadata).
5. Decide the right remediation: if a managed CI/platform hook intentionally enforces attribution, **document it or amend in a controlled post-step only if policy permits**—note also that `--no-verify` skips `pre-commit` and `commit-msg` but **`prepare-commit-msg` still runs even with `--no-verify`**.
6. In automated repos that enforce strict trailer policies, add a lightweight CI check on `git log --format=%B` so unexpected trailer regressions surface before merge.

## Pitfalls
- Checking only `.git/hooks/` and concluding 'no hooks exist' while global `core.hooksPath` points to `/etc/git-hooks` or an agent directory.
- Using `--no-verify` habitually, which also skips `pre-commit` secret scanners and linters.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
