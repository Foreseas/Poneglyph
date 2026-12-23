# Design high-contrast presentation slides for colorblind viewers: background

## Notes
Projectors and bright conference rooms further compress contrast compared to laptop monitors, so aiming above 7:1 for body text improves legibility for everyone, not only colorblind viewers.

## Result format
An accessible palette swatch list with verified contrast ratios, updated charts with direct labels/shapes, and a passed color-vision simulation check.

## Failure cases
- Brand palette includes low-contrast yellow or pastel green—reserve brand accents for decorative borders and use dark navy/charcoal for all text and data.
- Complex 8-series line chart is unreadable even with safe colors—split into small multiples or highlight 1–2 focus series in color and mute the rest in neutral gray.
- Embedded screenshots of dashboards fail contrast—redraw the key metric natively on the slide.

## Sources (checked 2026-12-23)
- W3C WCAG 2.1 Understanding Contrast (Minimum) 1.4.3: https://www.w3.org/WAI/WCAG21/Understanding/contrast-minimum.html
- W3C WCAG 2.1 Understanding Use of Color 1.4.1: https://www.w3.org/WAI/WCAG21/Understanding/use-of-color.html
- W3C WCAG 2.2 Understanding Non-text Contrast 1.4.11: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast
- Okabe & Ito Color Universal Design (CUD) Palette Reference: https://jfly.uni-koeln.de/color/
