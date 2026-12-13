---
name: compress-http-responses
description: "use this when enabling gzip or Brotli for HTTP responses, fixing wrong encodings served by a CDN, honoring q-values or deciding which responses to exclude for size, streaming or BREACH risk."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "http-compression, gzip, brotli, accept-encoding, vary, content-negotiation"
  example-task: "Serve smaller JavaScript files to Brotli and gzip clients without breaking shared caches or older clients."
---

# Compress HTTP responses

## When to use

Use for HTTP representation compression. Check for an existing encoder at the application, reverse proxy and CDN. Leave one layer in charge of selection, compression and validators.

## Prerequisites

Example uses Node.js 22+ with Brotli support and a bounded public JavaScript asset. Combine repeated Accept-Encoding field lines with commas. Use a fresh GET response before writing headers. Prefer precomputation for static content.

## Decision table

| Situation | Action |
| --- | --- |
| No header | Any coding is acceptable. Choose identity here for compatibility. |
| Empty field or explicit `gzip;q=0` | An empty field requests no coding. A zero weight excludes that coding even when a wildcard permits others. |
| Large CSS, JS, SVG or JSON | Serve a supported variant with the best acceptable weight. Prefer Brotli on equal weights here. |
| JPEG, ZIP, small payload, SSE or already encoded data | Usually skip recompression. Measure overhead, flushing and latency. |
| Secrets alongside attacker-controlled reflection | Separate content or disable compression for that response at every layer. TLS alone leaves a length side channel. |

## Steps / commands

1. Inspect `curl -sS -D - -o /dev/null -H 'Accept-Encoding: br, gzip' "$url"` and the identity response. Compare sizes and cache headers.
2. Build representations once at startup or build time. This selector accepts standard coding weights, prefers a requested coding over implicit identity, and returns no choice when all available variants are forbidden.

```js
const {brotliCompressSync, gzipSync} = require("node:zlib");
function build(raw) {
  return {br: brotliCompressSync(raw), gzip: gzipSync(raw), identity: raw};
}
function choose(header, variants) {
  const q = new Map();
  for (const item of (header ?? "").toLowerCase().split(",")) {
    const m = /^([\w*-]+)(?:\s*;\s*q=(0(?:\.\d{0,3})?|1(?:\.0{0,3})?))?$/.exec(item.trim());
    if (m) q.set(m[1] === "x-gzip" ? "gzip" : m[1], Number(m[2] ?? 1));
  }
  const score = k => q.get(k) ?? (k === "identity" ? 0 : q.get("*") ?? 0);
  const best = Object.keys(variants).filter(k => score(k) > 0)
    .sort((a,b) => score(b) - score(a))[0];
  if (best) return best;
  if (!q.has("identity") && q.get("*") !== 0) return "identity";
}
function serve(req, res, variants) {
  const k = choose(req.headers["accept-encoding"], variants);
  res.appendHeader("Vary", "Accept-Encoding");
  if (!k) { res.statusCode = 406; return res.end(); }
  if (k !== "identity") res.setHeader("Content-Encoding", k);
  res.setHeader("Content-Type", "text/javascript");
  res.setHeader("Content-Length", variants[k].length);
  res.end(variants[k]);
}
```

3. Pass a Buffer to `build` and reuse the result. This example takes the last valid weight for duplicates and ignores malformed items. Prefer your HTTP library’s parser for general-purpose negotiation. Use asynchronous codecs with backpressure for dynamic content.
4. Keep `Vary: Accept-Encoding` on identity and encoded responses, including corresponding 304s. Preserve existing Vary fields. Generate a distinct strong ETag per byte variant or use a suitable weak validator.

## Pitfalls

- Implicit identity is the fallback here. `*;q=0` also excludes identity unless a more specific identity weight permits it.
- `Content-Type` still describes the decoded media. Recompute length after encoding or omit it when streaming. Byte ranges apply to the selected encoded representation.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
