---
name: polish-web-interfaces
description: Make an existing website or app UI look polished, clean, and professional when it looks off, cluttered, unfinished, or inconsistent. Covers type scale and line length, spacing rhythm, alignment and optical icon centering, color and contrast (WCAG 2.2 text 4.5:1, large text and UI components 3:1), corner radii, borders and shadows, layout shift, and every interaction state (hover, keyboard focus, pressed, loading, empty, error, disabled), fixed through shared tokens while keeping the product's own visual style. Use design-websites to create a new site or visual direction from scratch and design-ui-interactions for menu, dialog, and navigation behavior.
metadata:
  version: "1.1.4"
  tags: "polish, frontend, app, ui, design, polished, ui-polish, visual-polish, look-and-feel, professional, clean-up, consistency, inconsistent, typography, spacing, alignment, contrast, design-tokens, css"
  requires: "code-reading, code-editing"
  example-task: "Make this website look more polished and professional; the landing page feels inconsistent and a bit off."
  resources: "references/ui-polish.md, references/icon-alignment.md, references/polish-audit.md"
  status: "verified"
  verified-by: "compared the thresholds with the WCAG 2.2 Understanding pages (1.4.1, 1.4.3, 1.4.11, 2.4.11, 2.5.8), web.dev on layout shift, MDN on text-wrap and text-box and the web edition of Bringhurst's rule on line length, and measured letter centering in Chrome 159"
  sources-checked: "2026-12-25"
  not-checked: "the rules of thumb without a source, such as five or six font sizes per screen and three review rounds"
---

# Polish web interfaces

"It looks off" is almost never one defect. It is the sum of many small
inconsistencies between elements that the eye compares side by side: two heading
sizes that are almost equal, gaps of 14, 16, and 18 pixels for the same role, an
icon that sits two pixels high, a gray label that fails contrast, a button whose
hover state shifts the layout. Polish is the removal of those near-misses by
giving every repeated role one value, not the addition of decoration.

## Mechanism

Perception is relative. Readers judge hierarchy from the ratio between sizes and
weights, rhythm from repeated spacing, alignment from shared edges, and quality
from whether states behave the same everywhere. Values that differ slightly read
as mistakes; values that differ clearly read as intent. So a small scale of
tokens (type sizes, spacing steps, radii, shadows, colors) applied consistently
looks more finished than many hand-tuned local values, and a fix applied to the
shared token or component propagates to every screen while a local override
drifts.

## Audit order

Work from the rendered page at real widths, not from the code alone. Look at the
largest effects first:

1. Hierarchy and type. Count distinct font sizes and weights on one screen; more
   than about five or six sizes usually signals drift. Body text measure of
   roughly 45 to 75 characters per line (`max-width: 65ch` is a common cap) keeps
   paragraphs readable. Line height for body text near 1.4 to 1.6, tighter for
   large headings. `text-wrap: balance` evens out short headings and
   `font-variant-numeric: tabular-nums` keeps columns of numbers aligned.
2. Spacing and alignment. Map every gap to the spacing scale and group related
   items closer than unrelated ones. Check that cards, text, and controls share
   left edges and that section padding repeats.
3. Color and contrast. WCAG 2.2 SC 1.4.3 requires 4.5:1 for normal text and 3:1
   for large text (24 CSS px, or about 18.66 px bold); SC 1.4.11 requires 3:1 for
   icons that carry meaning, focus indicators, and whatever else is needed to
   recognize a control or its state. A border needs it only when nothing else
   shows the control. Placeholder text counts as text and is the usual failure,
   next to gray secondary text; truly disabled controls are exempt.
   Do not rely on color alone for state (SC 1.4.1).
4. Surfaces. Use borders for structure and shadows for elevation, not both at
   full strength on the same card. Nested rounded corners look concentric when
   the outer radius equals the inner radius plus the padding between them.
5. Icons. Use one icon family, stroke width, and size per context, and check
   optical centering beside text; `text-box: trim-both cap alphabetic` centers
   the letters instead of the line box (see the icon alignment reference).
6. States. Review rest, hover, keyboard focus, pressed, loading, empty, error,
   and disabled for every repeated control. Focus must stay visible and must not
   be hidden under sticky headers (SC 2.4.11). Pointer targets of at least
   24 by 24 CSS px meet SC 2.5.8.
7. Stability and motion. Loading spinners, validation text, late images, and web
   fonts must not push content around; reserve space with fixed heights, `aspect-ratio`,
   or width and height attributes. Cumulative Layout Shift at or below 0.1 is
   the "good" Core Web Vitals threshold. Animate named properties, not
   `transition: all`, and honor `prefers-reduced-motion`.

## Failure modes

- Polishing a static happy-path screenshot while hover, error, and empty states
  stay rough.
- Adding gradients, shadows, or animation to make a change look bigger instead
  of fixing the inconsistent spacing or type underneath.
- Overriding one component locally so it no longer matches its siblings.
- Restyling into a different visual identity; polish keeps the product's style.
- Lowering contrast for a softer look until text or focus rings fail WCAG.
- Visual refinement that hides missing semantics, such as a styled `div` that
  replaced a real button and lost keyboard access.

## Verify

Before editing, fix the widths (for example 375, 768, and 1440 CSS px) and the
states to compare. Then work in rounds: render, compare with the target or the
earlier state, list concrete mismatches, fix the shared token or component, and
check the same widths and states again. Stop when no major mismatch is left or
after three rounds.

Confirm the main action still works with mouse and keyboard, contrast passes in a
checker, no new layout shift appears while loading, and the shared fix did not
distort nearby components. Report the specific defects resolved, what is left, and
every width or state that was not checked; never claim a browser check that did
not run.

Read [polish audit](references/polish-audit.md) for the thresholds and their
sources, [UI polish](references/ui-polish.md) for consistency theory, or
[icon alignment](references/icon-alignment.md) when text and symbols look uneven.
