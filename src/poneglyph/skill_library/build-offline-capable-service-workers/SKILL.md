---
name: build-offline-capable-service-workers
description: "Use this when adding a service worker for offline support, caching or a PWA. Covers registration scope, caching strategies (cache-first, network-first, stale-while-revalidate), versioning and update flow (skipWaiting, clients.claim), avoiding stale HTML, Workbox, and storage limits."
metadata:
  version: "1.0.1"
  tags: "service-worker, pwa, offline, workbox, caching-strategies, cache-api, web-app"
  example-task: "Make our documentation site work offline, but users must get new versions after deploys instead of stale pages forever."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Build offline capable service workers

## Decision table

| Situation | Do |
| --- | --- |
| Hashed static assets | precache at install (Workbox precacheAndRoute with revisioned manifest) |
| HTML pages | network-first with timeout, fall back to cache/offline page |
| API data that may be slightly stale | stale-while-revalidate with expiration |
| New version available | show 'reload to update' prompt, then postMessage skipWaiting |

## Commands and code

```javascript
import { precacheAndRoute } from 'workbox-precaching';
import { registerRoute } from 'workbox-routing';
import { NetworkFirst, StaleWhileRevalidate } from 'workbox-strategies';
precacheAndRoute(self.__WB_MANIFEST);
registerRoute(({ request }) => request.mode === 'navigate', new NetworkFirst({ networkTimeoutSeconds: 3 }));
registerRoute(({ url }) => url.pathname.startsWith('/api/'), new StaleWhileRevalidate({ cacheName: 'api' }));
```

## Pitfalls

- Never cache the service worker script itself with long max-age; browsers check it, but CDNs may serve stale copies.
- Cache-first for HTML pins users to old releases.
- A service worker at /static/sw.js controls only /static/; serve it from the root for full scope.
- Pages can call registration.unregister(), but open clients stay controlled until they unload, and a worker that serves stale cached pages may keep fixed page code from ever loading; plan a kill switch (a no-op worker at the same script URL).
