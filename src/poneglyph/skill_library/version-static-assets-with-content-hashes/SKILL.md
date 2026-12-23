---
name: version-static-assets-with-content-hashes
description: "Use this when deploys cause users to load stale JavaScript or CSS, or static assets are re-downloaded every visit. Covers content-hashed filenames with Cache-Control immutable, short or no-cache for HTML, service worker interplay, CDN purges, and keeping old assets available during rolling deploys."
metadata:
  version: "1.0.1"
  tags: "asset-versioning, cache-busting, content-hash, cache-control-immutable, cdn, deploys, static-assets"
  example-task: "After each deploy some users get a blank page with ChunkLoadError, and our CSS is re-downloaded on every page view. Fix asset caching."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Version static assets with content hashes

## Decision table

| Situation | Do |
| --- | --- |
| Hashed assets (app.3f9a1c.js) | Cache-Control: public, max-age=31536000, immutable |
| HTML entry points | Cache-Control: no-cache (revalidate) so new asset names are picked up |
| Rolling deploys or long-lived tabs | keep previous builds' assets on the CDN/bucket for days |
| ChunkLoadError in SPA | catch and reload once; old chunks missing is the root cause |

## Commands and code

```nginx
location /assets/ { add_header Cache-Control "public, max-age=31536000, immutable"; }
location = /index.html { add_header Cache-Control "no-cache"; }
# an add_header in a location drops all inherited add_header lines: repeat security headers there
# S3 sync: upload assets first, html last; do not --delete old assets on each deploy
```

## Pitfalls

- Query-string versioning (app.js?v=2) is ignored by some caches; use hashes in filenames.
- no-cache means revalidate, not do-not-store; no-store disables caching entirely.
- Deploying HTML before assets exist causes 404s; upload assets first.
- Service workers can serve stale HTML forever; version and update them deliberately.
