# Background: glassmorphism interfaces

## Notes
Glassmorphism mimics frosted glass: background content is blurred through a semi-transparent layer. The legibility of everything on the layer depends on what is behind it, which changes with scroll position, imagery and user content. Design for the worst case.

## Result format
Token table, the CSS with fallback, a contrast table listing text color, tint, worst-case background sample and ratio, and a note on which layers use glass and why.

## Failure cases
- Panel over user-uploaded images: contrast cannot be guaranteed from a fixed tint; use a stronger tint (>= .75 for dark glass) or a gradient scrim behind text.
- Forced colors (Windows High Contrast): backgrounds and shadows are replaced; borders keep the panel edge visible, so do not remove the border.
- Low-end mobile jank: drop the blur in a media query or for long lists and keep the tint.

## Sources (checked 2026-12-13)
- MDN backdrop-filter (Baseline 2024, newly available since September 2024): https://developer.mozilla.org/en-US/docs/Web/CSS/backdrop-filter
- MDN prefers-reduced-transparency (limited availability, experimental): https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-transparency
- WCAG 2.2 SC 1.4.3, 1.4.11 and Understanding Focus Appearance: https://www.w3.org/WAI/WCAG22/Understanding/focus-appearance.html
