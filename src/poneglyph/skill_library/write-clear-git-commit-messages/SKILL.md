---
name: write-clear-git-commit-messages
description: "use this when writing Git commit messages or setting team commit conventions: crafting a concise imperative subject line (<=50 chars) with optional Conventional Commits type, explaining why and trade-offs in the body wrapped at 72 chars, referencing issues/breaking changes cleanly, and keeping commits atomic. Not for interactive rebasing or branching models."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "git, commit-messages, conventional-commits, version-control, code-review, dev-workflow"
  example-task: "Rewrite a messy branch's commit messages into clear, atomic history explaining why each change was made."
---

# Write clear Git commit messages

## Rules
1. **One logical change per commit** (atomic): do not mix unrelated refactors, formatting churn and bug fixes in one commit.
2. **Subject line (line 1)**:
   - Imperative mood ("Add retry backoff", not "Added" or "Adds") — finishes "If applied, this commit will…".
   - Aim for ~50 characters where practical (hard cap 72; follow repository conventions such as Conventional Commits scopes when longer), no trailing period.
   - Optional Conventional Commits prefix if the repo uses it: `feat(auth): ...`, `fix(parser): ...`, `refactor:`, `docs:`, `test:`, `chore:`.
3. **Blank line (line 2)** separating subject from body.
4. **Body (wrap at 72 chars)**: explain **why** the change was needed, what problem existed, alternatives rejected and any non-obvious side effects — the diff already shows *what* changed.
5. **Footers**: `Fixes #123`, `Co-authored-by: ...`, or `BREAKING CHANGE: <migration note>`.

## Example
```
fix(webhook): verify HMAC against raw request body

Parsed JSON re-serialisation changes key order and whitespace, causing
valid signatures from Stripe to fail intermittently. Read and verify
the raw byte stream before parsing JSON.

Fixes #418
```

## Pitfalls
- Vague subjects ("WIP", "misc fixes", "update index.ts") that make `git log` and `git bisect` useless.
- Repeating the diff line by line instead of stating the motivation.

## Output
Clean commit message (subject + body + footer) ready for `git commit -m` or a team `commit-msg` guide.

## Common failure cases
- Repo already enforces commitlint: match its allowed types and scopes.
- Large squash-merge PR: write a clean squash summary covering the whole change rather than pasting 20 WIP commit lines.

See `references/background.md` for background notes, example prompt, and sources.
