# Pin GitHub Actions to full commit SHAs: background

## Notes
Git tags are mutable pointers; if an upstream maintainer account is compromised, a moving `@v4` tag can silently inject malicious code into every dependent CI run.

## Result format
Immutable, auditable workflow dependencies resistant to upstream tag mutation.

## Failure cases
- Action fails to resolve after pinning: confirm you used the commit SHA (`git rev-parse <tag>^{commit}`), not the tag object hash.
- Pinned SHAs go stale: pair SHA pinning with automated PR updates so security patches still flow.

## Sources (checked 2026-12-23)
- GitHub Docs: Secure Use Reference for GitHub Actions (https://docs.github.com/en/actions/reference/security/secure-use)
- OpenSSF Scorecard Pinned-Dependencies Check (https://github.com/ossf/scorecard/blob/main/docs/checks.md#pinned-dependencies)
