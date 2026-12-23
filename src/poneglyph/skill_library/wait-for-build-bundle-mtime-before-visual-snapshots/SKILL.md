---
name: wait-for-build-bundle-mtime-before-visual-snapshots
description: "use this when running automated visual regression or screenshot captures right after an incremental edit or hot-reload build and needing to ensure the compiled bundle on disk is newer than the source before rendering. Not for static files without a build step."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, testing, visual-regression, builds, screenshots, race-conditions"
  example-task: "Your headless screenshot script captures identical before-and-after images because the bundler finishes writing the gzipped output 1 second after the source edit."
---
# Wait for build bundle mtime before visual snapshots

## When to use / not
- Use whenever a screenshot or visual-diff runner reads a compiled artifact (e.g. `.bundle.gz`, `dist/app.js`, compiled CSS) triggered by an asynchronous file watcher or incremental build.
- Not for static HTML/CSS served directly without a compilation or bundling step.

## Steps
1. **Wait for explicit build completion first:** await the specific build process exit status, bundler completion event, or updated build manifest/hash (treat file `mtime`, size, and inode polling as fallback signals only when no build completion hook exists).
2. If falling back to filesystem polling, wait up to a bounded timeout (e.g. 15 s) until `artifact_mtime >= source_mtime`, size stabilizes across two consecutive checks, and any `.tmp` write completes.
3. If the bundler writes atomically via rename, verify the inode or SHA-256 hash changed from the pre-edit artifact rather than relying on fixed `sleep` guesses alone.
4. Trigger the headless browser or host renderer only after the build succeeds, disable HTTP/disk caches on the preview route, and **verify the browser actually received the new artifact** (e.g., via asset URL hash, response `ETag`, or build-ID header).
5. Diff the newly rendered screenshot against the baseline: allow legitimate identical builds (e.g. refactor-only edits), but investigate any **unexpected zero diff** after a visible UI edit as a likely stale-bundle or cache bug.

## Pitfalls
- Assuming a synchronous edit API guarantees the downstream asynchronous bundler has already flushed to disk.
- Using an arbitrary short `sleep 0.5` that passes on fast machines but flakes under CPU load.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
