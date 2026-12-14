# Background: editorial layouts

## Notes
Classic book typography recommends 45-75 characters per line with about 66 as the ideal for single-column text. On the web the ch unit approximates character width. Editorial pages mix a disciplined reading column with expressive display type and art direction.

## Result format
Type scale (display, headline, standfirst, body, caption, footnote), grid placement, figure and pull-quote treatment with accessibility notes, and a sample of the CSS.

## Failure cases
- Very narrow screens: drop the side notes into the flow after the paragraph they belong to.
- Pull quote needs to be a real quotation from a different source: then it is content, use <blockquote> with cite and do not hide it.
- Variable fonts not available: limit to two weights to keep loading cost down.

## Sources (checked 2026-12-13)
- MDN initial-letter (limited availability, not Baseline): https://developer.mozilla.org/en-US/docs/Web/CSS/initial-letter
- MDN text-wrap (balance Baseline 2024; pretty limited), hyphens, hanging-punctuation.
- WCAG 2.2 SC 1.3.1, 1.3.2, 1.4.8 (visual presentation, AAA: line length no more than 80 characters).
- Robert Bringhurst, The Elements of Typographic Style (measure 45-75, 66 ideal).
