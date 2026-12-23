---
name: avoid-react-useeffect-pitfalls
description: "Use this when React components misbehave because of useEffect: infinite loops, stale closures, race conditions on fetches, double runs in StrictMode, or derived state kept in effects. Covers when not to use an effect, dependency arrays, cleanup with AbortController, and data fetching libraries."
metadata:
  version: "1.0.1"
  tags: "react, useeffect, stale-closure, race-condition, strictmode, hooks, data-fetching"
  example-task: "Our search component fetches in useEffect; fast typing shows results for an older query and in dev every request fires twice. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Avoid react useeffect pitfalls

## Decision table

| Situation | Do |
| --- | --- |
| Value computable from props/state | compute during render (useMemo if expensive), not effect + setState |
| Respond to a user event | do it in the event handler, not in an effect watching state |
| Fetch on prop change | effect with AbortController cleanup or ignore flag; better a data library (TanStack Query, SWR) |
| Effect runs twice in dev | StrictMode remount check; make effects idempotent with cleanup, do not disable StrictMode |

## Commands and code

```javascript
useEffect(() => {
  const ac = new AbortController();
  fetch(`/api/search?q=${encodeURIComponent(q)}`, { signal: ac.signal })
    .then(r => { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); }).then(setResults)
    .catch(e => { if (e.name !== 'AbortError') setError(e); });
  return () => ac.abort();
}, [q]);
```

## Pitfalls

- Objects or functions created in render as dependencies change every render and loop the effect; memoize or move them inside.
- Silencing react-hooks/exhaustive-deps hides stale closures; use functional setState or refs instead.
- Effects usually run after paint (an effect caused by a click may run before it); layout measurements that must not flicker need useLayoutEffect.
- Server components and frameworks change where fetching belongs; prefer framework loaders when available.
