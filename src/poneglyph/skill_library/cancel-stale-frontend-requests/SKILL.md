---
name: cancel-stale-frontend-requests
description: "Use this when UI shows results from an older request (search-as-you-type, tab switches, filters) or wastes requests. Covers AbortController in fetch and axios, request sequencing with ids, debouncing input, TanStack Query key-based cancellation, and server-side effects of aborted requests."
metadata:
  version: "1.0.0"
  tags: "abortcontroller, race-condition, search-as-you-type, debounce, fetch, frontend, stale-response"
  example-task: "Typing 'react' in our search box sometimes shows results for 'rea' because responses arrive out of order. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Cancel stale frontend requests

## Decision table

| Situation | Do |
| --- | --- |
| New request supersedes old | abort previous via AbortController before starting the next |
| Library without abort | track a request sequence number, ignore responses that are not the latest |
| Too many requests while typing | debounce 200-300ms, min query length |
| Using TanStack Query/SWR | query key includes the term; pass the provided signal to fetch |

## Commands and code

```javascript
let current;
async function search(q) {
  current?.abort();
  current = new AbortController();
  try {
    const r = await fetch(`/api/search?q=${encodeURIComponent(q)}`, { signal: current.signal });
    render(await r.json());
  } catch (e) { if (e.name !== 'AbortError') throw e; }
}
```

## Pitfalls

- Aborting a fetch does not stop work already running on the server; heavy endpoints should check for client disconnect.
- Aborting a mutation (POST) does not undo it; never rely on abort for consistency.
- Debounce alone does not fix ordering; a slow earlier request can still arrive last.
- Axios supports signal since 0.22; CancelToken is deprecated.
