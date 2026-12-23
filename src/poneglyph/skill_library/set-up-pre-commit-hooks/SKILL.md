---
name: set-up-pre-commit-hooks
description: "Use this when a team wants formatting, linting and secret checks before commits. Covers the pre-commit framework config, pinned hook revisions, running on changed files vs all files, CI enforcement, fast hooks only, skipping safely, and language-specific alternatives (husky + lint-staged)."
metadata:
  version: "1.0.1"
  tags: "pre-commit, git-hooks, husky, lint-staged, linting, formatting, secret-scanning"
  example-task: "Set up pre-commit hooks for our Python and TypeScript monorepo: formatting, linting and secret detection, enforced in CI too."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Set up pre commit hooks

## Decision table

| Situation | Do |
| --- | --- |
| Polyglot repo | pre-commit framework with .pre-commit-config.yaml |
| JS-only repo | husky + lint-staged |
| Enforcement | run pre-commit run --all-files in CI; local hooks are optional for developers |
| Slow checks (full test suite, type check of whole repo) | CI or pre-push, not pre-commit |

## Commands and code

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.0
    hooks: [{ id: ruff, args: [--fix] }, { id: ruff-format }]
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.21.0
    hooks: [{ id: gitleaks }]   # staged changes only; scan full history in CI
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v5.0.0
    hooks: [{ id: end-of-file-fixer }, { id: check-merge-conflict }, { id: check-added-large-files }]
# pre-commit install && pre-commit autoupdate
```

## Pitfalls

- Local hooks can be bypassed with --no-verify; CI must re-run them.
- Unpinned or floating revs make results differ between machines; pin and autoupdate deliberately.
- Hooks that modify files fail the commit; developers re-stage and commit again (expected).
- Secret scanning at commit time is a backstop; leaked secrets still need rotation.
