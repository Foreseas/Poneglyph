# Wait for build bundle mtime before visual snapshots: background

## Notes
Asynchronous bundlers often lag 0.5–3 seconds behind source writes. Waiting for explicit build completion and verifying the browser loaded the new artifact (with `mtime`/size/inode as fallbacks) prevents silent stale-render false positives.

## Result format
Visual snapshots verified to reflect the newly built artifact received by the browser, minimizing stale-bundle false passes.

## Failure cases
- Artifact mtime never advances before timeout: check bundler stderr/logs for syntax or type errors that prevented emitting a new bundle.
- Filesystem has 1-second mtime granularity: fall back to comparing SHA-256 hashes before and after the edit.

## Sources (checked 2026-12-23)
- POSIX `stat(2)` st_mtim specification (https://pubs.opengroup.org/onlinepubs/9699919799/functions/stat.html)
- Playwright Visual Comparisons Best Practices (https://playwright.dev/docs/test-snapshots)
