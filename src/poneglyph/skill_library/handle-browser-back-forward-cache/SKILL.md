---
name: handle-browser-back-forward-cache
description: "Use this when pages restored from the back/forward cache (bfcache) show stale state, or pages are excluded from bfcache and load slowly on back navigation. Covers pageshow/pagehide with persisted, unload handlers blocking bfcache, Cache-Control no-store effects, open connections, and testing in DevTools."
metadata:
  version: "1.0.0"
  tags: "bfcache, back-forward-cache, pageshow, unload, navigation, web-performance, session-state"
  example-task: "After logout, pressing Back shows the logged-in account page; separately our product pages are never bfcache-eligible. Fix both."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle browser back forward cache

## Decision table

| Situation | Do |
| --- | --- |
| Need to refresh state when restored | pageshow event with event.persisted true |
| Page blocked from bfcache by unload handler | replace unload with pagehide or visibilitychange |
| Sensitive pages after logout | re-check auth on pageshow persisted and redirect; no-store also excludes from bfcache in many browsers |
| Check eligibility | DevTools Application > Back/forward cache > Test |

## Commands and code

```javascript
window.addEventListener('pageshow', (e) => {
  if (e.persisted) { refreshCart(); checkSession().then(ok => { if (!ok) location.replace('/login'); }); }
});
window.addEventListener('pagehide', () => navigator.sendBeacon('/analytics', payload()));
// do NOT: window.addEventListener('unload', ...)
```

## Pitfalls

- Open WebSocket or IndexedDB transactions may block bfcache; close them on pagehide and reopen on pageshow.
- Analytics counting page loads miss bfcache restores unless they listen to pageshow.
- unload is unreliable on mobile and deprecated in Chrome; use pagehide/visibilitychange.
- Cache-Control: no-store pages are being allowed into bfcache in some browsers under conditions; do not rely on it for security.
