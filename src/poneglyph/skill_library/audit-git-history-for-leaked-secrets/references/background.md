# Audit git history for leaked secrets: background

## Notes
Rotating the credential immediately shrinks blast radius from catastrophic to zero; scrubbing git history is only secondary hygiene.

## Result format
Scanner tool/version, redacted finding count (real vs false positive), rotation timestamps, history-rewrite SHA note (if done) and CI hook status.

## Failure cases
- False-positive storm from lockfiles or hashed test snapshots: tighten allowlist paths narrowly instead of disabling rules globally.
- Collaborator accidentally pushes the old secret back later: instruct everyone to re-clone (or reset onto the rewritten history) and enforce server-side push protection.

## Sources (checked 2026-12-22)
- Gitleaks official documentation (github.com/gitleaks/gitleaks)
- GitHub Docs on removing sensitive data & git-filter-repo (docs.github.com)
- Primary guidance reference: https://github.com/trufflesecurity/trufflehog
