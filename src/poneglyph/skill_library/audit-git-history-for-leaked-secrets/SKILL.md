---
name: audit-git-history-for-leaked-secrets
description: "use this when checking a repository (current files plus past commits, branches and tags) for accidentally committed API keys, private keys, tokens or .env files using gitleaks/trufflehog and responding safely. Not for redacting already-public forks magically without rotating credentials."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, security, git, secrets, incident-response"
  example-task: "Scan a repository's full git history with gitleaks, rotate an exposed API token immediately, and rewrite history safely before adding a pre-commit secret check."
---
# Audit git history for leaked secrets

## When to use / not
- Use before making a private repo public, during security reviews or after an accidental secret commit.
- Not a reason to skip credential rotation once a secret touched any remote or shared branch.

## Steps
1. Rotate/revoke FIRST if a real credential was ever pushed to a remote or CI log (assume bots scraped it within minutes); history rewriting does NOT un-expose a leaked key.
2. Scan full history and working trees with current redacted commands: `gitleaks git --redact .` (history) and `gitleaks dir --redact .` (working tree); if using TruffleHog, prefer `--no-verification` unless authorized because live verification sends credentials to third-party endpoints and can trigger alerts or expose secrets.
3. Triage every finding carefully—never print full secrets into terminal logs, tickets or commits; distinguish real credentials from test fixtures, docs placeholders and example strings (mark verified false positives narrowly in .gitleaksignore / baseline).
4. If the secret must also be purged from git history (only after coordinating with collaborators on force-push impacts), use git filter-repo --replace-text or --invert-paths (never legacy filter-branch), verify with a fresh secret scan, expire reflogs/ask hosting support to clear cached PR refs if needed.
5. Investigate misuse and prevent repeats: after rotating exposed credentials, audit access/billing logs for unauthorized use, then add a local pre-commit hook (`gitleaks git --pre-commit --staged --redact`) and CI secret-scanning job, and confirm `.env`/key patterns are in `.gitignore`.

## Pitfalls
- Running git rm .env in a new commit and assuming the secret is gone: it stays readable forever in earlier git history.
- Pasting the leaked key into a bug ticket or chat message while asking how to remove it.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
