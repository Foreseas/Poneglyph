# Usage-Matched Motion Tokens

Motion stays coherent when duration, easing, distance, scale, and blur come from a shared token scale keyed by *usage role*—modal close, tooltip appear, stagger offset—not by matching raw millisecond numbers.

## Mechanism

A token is a named slot in a small motion vocabulary (for example quick close vs fast open vs stagger offset). Each slot documents the situations it is for. Refining ad-hoc CSS or motion values means: infer what the motion *does* in the UI, look up the token whose documented usage matches, then replace the literal with that token. Numbers may differ; the usage must align. If no token usage fits, leave the value alone rather than snapping to the nearest duration.

The same scale keeps open/close asymmetry, hover in/out, and stagger rhythm consistent across components. Pair this with element verb transitions when choosing *which* transition recipe to apply; tokens keep the *feel* of many recipes on one beat.

## Application rules

- Infer usage from selectors, component names, and verbs (close, appear, swap, reveal, stagger)—never from “300ms looks close to 250ms.”
- Map only when documented usages line up; otherwise record “no matching token usage” and skip.
- Keep prefers-reduced-motion overrides on every animated surface so reduced-motion users get an instant or static path.
- Prefer transforming opacity/transform (and tokenized blur/scale/distance) over layout thrash; do not use `transition: all`.
- Animate inner pieces (badge dot, page section, label) rather than an outer layout container when the container’s box is shared or already settled.
- Prefer explicit animation restart or cancellation APIs. If a class-driven replay needs a layout read to restart, isolate it and check its rendering cost.
- Clean up closing state on completion or cancellation, including reduced-motion paths, so the next open starts predictably.
- First paint of an already-settled state must not animate—same idea as a floating label that is already raised when the field loads (floating label input).

## Failure modes

- **Number matching:** swapping 300ms → a 150ms token because the digits are “nearby,” even though the usages differ—motion feels random across screens.
- **Forced tokenization:** inventing a mapping when no usage fits; better to leave the literal.
- **Stripped reduced-motion:** removing the reduce media query “for simplicity” fails accessibility and audits.
- **Outer-container animation:** animating a wrapper that also lays out siblings causes jank and broken origin points.
- **Missing reflow / close cleanup:** replays skip or open from the wrong scale; close classes stick and poison the next cycle.
- **`transition: all`:** unrelated property changes hitch a free ride and make polish regressions hard to localize.
- **Animating settled first paint:** labels, pills, or panels that are already in their end state flash or slide in on load—users read that as broken, not delightful.
