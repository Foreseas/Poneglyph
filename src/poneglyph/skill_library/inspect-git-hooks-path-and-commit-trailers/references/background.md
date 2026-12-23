# Inspect Git core.hooksPath and unexpected commit trailers: background

## Notes
`git config --show-origin --get-all core.hooksPath` is the fastest single command to pinpoint where an external hook directory is configured.

## Result format
Identified config origin + hook script responsible for trailers, verified `git log -1` output, and compliant policy fix.

## Failure cases
- Global config is read-only in a container: override only for your authorized repo workflow via `git -c core.hooksPath=...` if policy allows, or escalate to platform maintainers.
- Already-pushed commits contain unwanted trailers: coordinate before rewriting history—never force-push shared branches without team approval.

## Sources (checked 2026-12-23)
- Git Official Documentation, `githooks(5)` & `git-config(1)` (https://git-scm.com/docs/githooks ; https://git-scm.com/docs/git-config)
- Git Official Documentation, `git-interpret-trailers(1)` (https://git-scm.com/docs/git-interpret-trailers)
