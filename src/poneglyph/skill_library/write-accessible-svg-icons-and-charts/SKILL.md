---
name: write-accessible-svg-icons-and-charts
description: "use this when embedding inline SVG icons, logos or simple data charts in HTML so screen readers and keyboard users handle them properly: hiding decorative icons with aria-hidden, giving standalone meaningful icons role='img' and accessible names, keeping focusable elements clear, avoiding broken viewBox scaling, and providing text alternatives for SVG charts. Not for CSS layout or complex D3 visual design."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "frontend, svg, accessibility, a11y, html, wcag"
  example-task: "Make an inline SVG icon set and a bar chart accessible to screen readers and keyboard users."
---

# Write accessible SVG icons and charts

## Rules by SVG role
1. **Decorative icon beside visible text** (e.g. magnifying glass inside `<button><svg>…</svg> Search</button>`):
   - Add `aria-hidden="true"` and `focusable="false"` on `<svg>` so screen readers do not announce "image" or "graphic" twice.
2. **Icon-only button or link** (no visible label):
   - Put the accessible name on the **button/link** (`aria-label="Close dialog"` or visually hidden `<span class="sr-only">Close dialog</span>`) and mark the `<svg aria-hidden="true" focusable="false">`.
3. **Standalone meaningful graphic / logo / simple chart**:
   - Add `role="img"` on `<svg>`;
   - Give it an accessible name via `aria-labelledby="chart-title-1"` pointing to an inline `<title id="chart-title-1">…</title>` (use a **unique `id`** per inline SVG instance if graphics repeat on the same page, plus an optional `<desc>` for a 1-sentence summary).
4. **Data charts need a real text/table fallback**: do not expect a screen reader to parse 40 `<rect>` bars — include a concise summary caption and/or an accessible HTML `<table>` (visible or toggleable) with the underlying values.
5. **Sizing & contrast**: always include `viewBox="0 0 W H"`, use `currentColor` for monochrome icons so dark mode / Windows High Contrast (`forced-colors`) work automatically, and meet WCAG 3:1 non-text contrast for meaningful graphics.

## Pitfalls
- Relying on `<title>` alone without `role="img"` and `aria-labelledby` (inconsistent across Safari/VoiceOver and JAWS).
- Missing `currentColor` so dark icons disappear in dark mode or Forced Colors mode.

## Output
Accessible inline SVG markup for each case (decorative, icon button, standalone graphic, chart) + contrast/forced-colors check.

## Common failure cases
- SVG loaded via `<img src="icon.svg">`: treat like any `<img>` — use `alt=""` if decorative, or descriptive `alt="..."` if meaningful.

See `references/background.md` for background notes, example prompt, and sources.
