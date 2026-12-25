# Icon and Label Optical Alignment

Icon+label controls look wrong when geometric centering and optical centering diverge. Flex layout centers boxes; users judge the apparent center of the glyph against the apparent center of the text. SVG stroke icons and small status dots often sit high or low relative to Latin and monospace text even when CSS measurements match. This is a concrete case of the consistency control described in ui polish.

## Mechanism

A flex row with `align-items: center` aligns the margin boxes of its children. An icon's box includes viewBox padding and stroke weight that the eye does not treat as mass. Text has baseline bias: letterforms often sit lower in the line box than its geometric midpoint, and how much depends on the font. Measured in Chrome 159 with six common fonts, the middle of lowercase letters sat 9 to 17% of the font size too low, while the middle of capitals was between 1% too high (Arial) and 7% too low (Segoe UI). That is why a nudge tuned for one font is wrong in another. Applying `line-height: 1` to the whole control collapses the text line box and can make either side look wrong after further "optical" tweaks. Nested wrappers that force their own line-height or translation compound the mismatch and produce recipes that cannot be shared across pickers, pills, and headers.

Status dots as loose `inline-block` elements next to a raw text node are another common failure: the control has no single fixed height, so rest, hover, and disabled states reflow alignment independently.

## Application rules

- Prefer one flex row: `inline-flex` (or `flex`) with `align-items: center` and a consistent gap. Give toolbar buttons a fixed height so icon and label share one cross-axis.
- Keep the icon and the primary label as direct flex children. Use `shrink-0` on the icon. Put multi-line description under the primary label, not beside it.
- Keep the control's type scale. If you need a tight line box, apply `line-height: 1` to the short label only—not to the entire button when that shifts the icon relative to the word.
- Prefer simple fixed-size SVG icons over multi-layer wrappers that invent independent line-height or vertical translation. Add wrappers only when a shared slot is required for every control.
- Before nudging, let the browser remove the uneven space: `text-box: trim-both cap alphabetic` on the label trims its box to the height of the capitals, so `align-items: center` centers the letters themselves (measured: within 0.01 px of the icon in all six fonts). It works in all current major browsers since August 2026 (MDN); older ones ignore it and keep the previous look.
- If a one-pixel optical nudge is still required, apply it only after geometric flex alignment is correct, and verify on the real control. Do not reuse the same nudge for stroke icons and status dots without checking each context.
- For command pills with a status dot, use a fixed pill height, center the row, wrap the command text in a span, and keep the same structure for every command so the band reads as one system.

## Failure modes

- Nudging icons down because they "look high," then finding the text higher than the icon—the reverse optical error.
- Applying `leading-none` to the whole control and "fixing" with nested slots until every sibling control uses a different recipe.
- Aligning only a happy-path screenshot: monospaced command pills, title-case labels, and dense SVGs need the same invariant checked in the actual row.
- Fixing one picker while command pills, menu headers, and status rows keep the old mismatch, so the product still feels uneven even though one control is correct.
