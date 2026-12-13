---
name: track-application-errors
description: "use this when browser errors arrive ungrouped, duplicated, minified or with sensitive context. Configure Sentry JavaScript error sampling, release IDs, fingerprints, source map upload and pre-send filtering."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "error-tracking, sentry, source-maps, sampling, grouping, data-scrubbing"
  example-task: "Group checkout crashes across releases and show original source lines without sending customer data."
---

# Track application errors across releases

## When to use

Start with actionable exceptions, expected volume, allowed fields and a reproducible staging error. Use independent request metrics for availability. Sampled event counts cannot provide an exact failure rate.

## Prerequisites

Example uses `@sentry/browser` 11.x and Sentry CLI 4 with a configured destination and CI-only upload credential. Supply a public DSN, immutable build ID, environment and an exact set of approved public bundle URLs from the build manifest.

## Decision table

| Situation | Action |
| --- | --- |
| Same stack and cause | Keep default grouping and use release or environment to filter issues. |
| One generic stack hides several operations | Use `["{{ default }}", operation]` with a controlled operation enum. Avoid IDs, URLs and messages. |
| Expected handled outcomes | Count separately or drop explicitly. Capture unexpected failures at one boundary. |
| High event volume | Adjust error `sampleRate` separately from trace `tracesSampleRate`. Preserve rare critical paths using a deliberate sampling policy. |

## Steps / commands

1. Inspect `npm ls @sentry/browser` and `sentry --version`. Initialize once before application code. This restrictive example forwards only errors with approved bundle frames. It discards free-text messages and arbitrary context.

```js
import * as Sentry from "@sentry/browser";
function startTracking(dsn, release, environment, assets) {
  Sentry.init({
    dsn, release, environment, sampleRate: 1.0, maxBreadcrumbs: 0,
    dataCollection: {userInfo: false, cookies: false, httpHeaders: false,
      httpBodies: [], urlQueryParams: false, stackFrameVariables: false},
    beforeSend(event) {
      const ex = event.exception?.values?.at(-1);
      const frames = (ex?.stacktrace?.frames ?? []).filter(f => assets.has(f.filename))
        .map(({filename, lineno, colno}) => ({filename, lineno, colno}));
      if (!frames.length) return null;
      const type = ["TypeError", "RangeError", "SyntaxError"].includes(ex.type) ? ex.type : "Error";
      const images = (event.debug_meta?.images ?? []).filter(i => assets.has(i.code_file))
        .map(({type, code_file, debug_id}) => ({type, code_file, debug_id}));
      return {event_id: event.event_id, timestamp: event.timestamp,
        platform: "javascript", release, environment, debug_meta: {images},
        exception: {values: [{type, value: "redacted", stacktrace: {frames}}]}};
    }
  });
}
```

2. Call `startTracking(dsn, buildId, "staging", new Set(bundleUrls))` with release-specific inputs. For a handled unexpected error call `Sentry.captureException(error)` once. If overriding grouping, include the reviewed fingerprint in the returned event. This filter intentionally drops message-only events.
3. Build minified JavaScript and matching source maps together. In a private build directory inspect first, inject Debug IDs once, then upload to the intended project before deployment.

```sh
sentry sourcemap inject ./dist --dry-run
sentry sourcemap inject ./dist
sentry sourcemap upload ./dist
```

4. Deploy the exact injected JavaScript. Compute integrity hashes after injection. Keep maps with source content private. Trigger a fresh staged exception twice and another from a different stack. Check issue grouping and original line numbers.

## Pitfalls

- The default error sample rate is 1.0. Global sampling can drop the critical errors a subsequent filter would keep. Tracing, logs, attachments and replay require independent privacy controls.
- The older `sentry-cli` binary spells the subcommand `sourcemaps`. `dataCollection` exists since SDK 10.57 and replaces the deprecated `sendDefaultPii`; from 11 its rich defaults (user identity, bodies) always apply, so turn categories off explicitly. Inspect emitted envelopes, server-side enrichment and retention before enabling collection.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
