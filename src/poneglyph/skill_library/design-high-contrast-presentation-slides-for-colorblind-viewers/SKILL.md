---
name: design-high-contrast-presentation-slides-for-colorblind-viewers
description: "use this when choosing accessible color palettes, contrast ratios, and redundant visual cues (labels, shapes, patterns) for presentation slides and charts so color-vision-deficient viewers read them effortlessly. Not for full WCAG web-app code audits."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "design, accessibility, presentations, colorblind, contrast"
  example-task: "Audit and fix a 15-slide quarterly deck's colors and charts so red-green colorblind viewers can read every series clearly."
---
# Design high-contrast presentation slides for colorblind viewers

## When to use / not
- Building slide decks, reports, or data charts for mixed audiences where roughly 1 in 12 men and 1 in 200 women have color-vision deficiency.
- Full HTML/ARIA keyboard-navigation compliance testing for interactive web applications.

## Steps
1. Meet WCAG AA contrast ratios on every slide and verify palette hue separation AND luminance contrast separately: at least 4.5:1 for normal text, 3:1 for large text (>=18 pt regular / >=14 pt bold), and >=3:1 for essential graphical elements per WCAG 1.4.11 Non-text Contrast.
2. Never rely on color alone to convey meaning—pair colors with direct text labels, distinct marker shapes (circle/square/triangle), or dashed vs. solid line styles.
3. Replace red-green status indicators with colorblind-safe palettes such as Okabe-Ito (`#0072B2`, `#D55E00`, etc.) plus explicit icons (`✓` / `!` / `✕`)—note that lighter Okabe-Ito swatches like `#E69F00` (~2.25:1) and `#56B4E9` (~2.31:1) fall below 3:1 on white, so darken essential lines/markers or outline them with a high-contrast stroke.
4. Place data labels directly beside lines or bars instead of forcing viewers to match tiny legend swatches across the slide.
5. Run a deuteranopia/protanopia simulator (such as Coblis, Color Oracle, or browser DevTools vision emulation) and a grayscale print preview on every chart slide.
6. Keep slide backgrounds clean and solid (avoid busy photo backgrounds behind text without a dark scrim).

## Pitfalls
- Using classic red/amber/green stoplight dots with no text or shape difference.
- Putting light gray text on white slides for 'minimalist' aesthetics—projectors wash out low-contrast text completely.
- Using rainbow heatmaps instead of perceptually uniform palettes like Viridis or Cividis.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
