---
name: improve-interaction-to-next-paint
description: "Use this when a page feels sluggish on clicks and typing (Core Web Vitals INP above 200ms). Covers the INP phases (input delay, processing, presentation), long tasks, yielding with scheduler.yield or setTimeout, splitting event handlers, avoiding layout thrashing, large DOM, and third-party script impact."
metadata:
  version: "1.0.0"
  tags: "inp, core-web-vitals, long-tasks, scheduler-yield, responsiveness, web-performance, main-thread"
  example-task: "Our filter checkboxes take 600ms to respond on mid-range phones. Improve INP."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Improve interaction to next paint

## Decision table

| Situation | Do |
| --- | --- |
| Handler does heavy work | update UI first, then yield and do the rest (scheduler.yield(), fallback setTimeout 0) |
| Long input delay | break up long tasks from hydration or third parties; defer non-critical scripts |
| Large DOM re-render | virtualize lists, memoize, avoid re-rendering the whole tree |
| Forced reflows | batch DOM reads before writes |

## Commands and code

```javascript
async function onFilterChange(e) {
  showSpinner();                       // visible feedback first
  await (globalThis.scheduler?.yield?.() ?? new Promise(r => setTimeout(r, 0)));
  const results = applyFilters(state); // heavy
  render(results);
}
// measure: import { onINP } from 'web-vitals/attribution'; onINP(console.log)
```

## Pitfalls

- INP reports the worst (near p98) interaction of a visit; one slow dialog can dominate.
- Debouncing hides responsiveness problems in lab tests but users still wait; give immediate visual feedback.
- Reading offsetHeight after writing styles in a loop forces synchronous layout each iteration.
- Test on throttled CPU (4x-6x) or real low-end devices; developer laptops hide INP issues.
