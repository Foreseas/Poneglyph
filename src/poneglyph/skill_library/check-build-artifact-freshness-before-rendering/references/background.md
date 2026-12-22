# Check build artifact freshness before rendering: background

## Notes
Comparing mtime + sha256 takes milliseconds and catches stale-cache illusions immediately.

## Result format
Source/artifact timestamps and hashes, poll wait duration, before/after screenshot hash delta and visual check outcome.

## Failure cases
- Artifact mtime advances yet rendered output still looks stale: check HTTP/browser cache headers, service workers or whether two output directories exist and the renderer reads the other one.
- Build silently errored and left the previous good bundle intact: inspect bundler stderr/log timestamp and remove stale output in CI clean builds.

## Sources (checked 2026-12-22)
- GNU Make / Ninja artifact timestamp freshness model (ninja-build.org)
- Playwright visual regression screenshot & determinism docs (playwright.dev/docs/test-snapshots)
