# Polish Audit Thresholds and Sources

Background numbers for judging whether an interface looks finished. They are
measurable, so a polish pass can be checked instead of argued about.

## Thresholds

| Area | Check | Threshold | Source |
|---|---|---|---|
| Text contrast | Normal text against its background | at least 4.5:1 (AA) | WCAG 2.2 SC 1.4.3 |
| Large text contrast | 24 CSS px, or about 18.66 CSS px bold | at least 3:1 (AA) | WCAG 2.2 SC 1.4.3 |
| Non-text contrast | Meaningful icons, focus indicators, and what identifies a control or its state (an input border when nothing else shows the field) | at least 3:1 against adjacent colors; inactive controls exempt | WCAG 2.2 SC 1.4.11 |
| Use of color | State or meaning conveyed by color alone | not allowed; add text, icon, or shape | WCAG 2.2 SC 1.4.1 |
| Focus visibility | Focused control hidden by sticky header, banner, or overlay | must not be entirely hidden (AA) | WCAG 2.2 SC 2.4.11 |
| Target size | Pointer target size or spacing | at least 24 by 24 CSS px, with listed exceptions (AA) | WCAG 2.2 SC 2.5.8 |
| Layout stability | Cumulative Layout Shift at the 75th percentile | 0.1 or less is "good" | web.dev Core Web Vitals (CLS) |
| Line length | Characters per line of body text, single column | about 45 to 75, 66 often cited as ideal | Bringhurst, The Elements of Typographic Style |
| Motion preference | User asked the OS for reduced motion | honor `prefers-reduced-motion` | CSS Media Queries Level 5 |

## How to measure

- Contrast: browser DevTools color picker shows the ratio; axe or Lighthouse
  report SC 1.4.3 failures. Check placeholder and secondary text, and text over
  images or gradients at its worst point. Disabled controls are exempt from the
  criterion, but text that only looks disabled is not.
- Layout shift: Lighthouse and the Performance panel record CLS and highlight
  the shifting nodes. Throttle the network so late fonts and images show up.
- Spacing and type drift: list the computed `font-size`, `gap`, `padding`, and
  `border-radius` values in use on one screen; near-duplicates (15 and 16 px,
  6 and 8 px radius) are candidates for merging into one token.
- States: force `:hover`, `:focus-visible`, and `:active` in DevTools and render
  loading, empty, and error data on purpose.

## Mechanisms behind the numbers

- Contrast ratios come from relative luminance, so a light gray that "looks
  fine" on a bright monitor can fail on a dim or glare-affected screen; the
  ratio is a device-independent floor.
- Layout shift is scored as impact fraction times distance fraction of moved
  content, so one late banner at the top of the page can cost more than many
  small shifts lower down.
- Long lines make the return sweep to the next line error-prone; very short
  lines break phrases and add eye movement. The measure range is a long-standing
  typographic convention rather than a hard law, so treat it as a default.

## Failure modes

- Passing an automated contrast check on the default theme while the dark theme,
  hover color, or text-on-image hero fails.
- Fixing CLS on desktop only; mobile layouts shift more because content wraps.
- Treating these thresholds as the whole of polish. They are floors for
  readability and stability; consistency of repeated roles is the larger effect.
