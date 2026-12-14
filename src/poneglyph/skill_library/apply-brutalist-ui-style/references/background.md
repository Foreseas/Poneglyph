# Background: brutalist interfaces

## Notes
Web brutalism borrows the name from raw-concrete architecture: honest structure, no disguise. Neo-brutalism (popular in product UI since about 2022) keeps the attitude but adds a consistent system: thick outlines, hard shadows and flat fills.

## Result format
Token table, component examples (card, button, input, nav) with default/hover/active/focus/disabled states, contrast ratio per text/fill pair, and a note on motion handling.

## Failure cases
- Brand color is a pure primary: use it as a fill under black text or as large type, measure every pair.
- Client wants "raw" but the audience is conservative (finance, health): suggest the minimal Swiss variant.
- Layout uses CSS transforms for collage effects: test keyboard order and zoom to 400%.

## Sources (checked 2026-12-13)
- WCAG 2.2: SC 1.3.2, 1.4.1, 1.4.3, 1.4.10, 1.4.11, 2.2.2, 2.3.1 (https://www.w3.org/TR/WCAG22/).
- Contrast ratios computed with the WCAG relative luminance formula.
