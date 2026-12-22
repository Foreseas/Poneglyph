---
name: check-build-artifact-freshness-before-rendering
description: "use this when an edit-build-render loop produces screenshots or test runs that look suspiciously identical to before the edit, because a background bundler or file writer had not finished updating the compiled bundle yet. Not for debugging pure CSS specificity bugs once freshness is verified."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, build, visual-testing, debugging, reliability"
  example-task: "Confirm a compiled bundle file is newer than its source file and compare screenshot hashes before trusting a visual verification pass after an edit."
---
# Check build artifact freshness before rendering

## When to use / not
- Use in automated UI edits, live-reload screenshot harnesses, canvas renderers and async build pipelines.
- Not for replacing proper build exit-code handling when a synchronous compiler command fails outright.

## Steps
1. Tie every successful build to an explicit input digest (git SHA + dirty diff or source sha256) and a stamped artifact ID/hash BEFORE launching the render/screenshot step—do not rely on filesystem `mtime` alone.
2. Wait/poll with a short bounded timeout (e.g. up to 10–15 s, polling every 250 ms) until artifact mtime >= source mtime AND file size stabilizes/changes, rather than sleeping a blind guessed constant when builds vary in speed.
3. Verify the renderer actually loaded that exact artifact ID/digest (e.g. via build manifest, response header or debug metadata)—screenshot pixel/hash changes alone cannot prove freshness because dynamic timestamps, animations or font jitter also change hashes.
4. Inspect the rendered PNG visually (or compare pixel diff count) before declaring an edit verified; identical before/after hashes after a visible edit mean stale cache, wrong target file or failed silent build.
5. Fail loudly on timeout rather than silently screenshotting an old artifact and marking the change passed.

## Pitfalls
- Running a headless browser immediately after an async write returns: captures the previous bundle and creates false confidence or wasted debugging.
- Assuming "exit 0" from a file-edit RPC means background rebundling already flushed to disk.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
