---
name: apply-brutalist-ui-style
description: "use this when a site or UI should look brutalist or neo-brutalist: raw, loud, thick black borders, hard offset shadows without blur, flat saturated colors, visible structure, system or monospace fonts. Covers tokens, CSS, contrast traps of pure primaries and motion or reading-order pitfalls. Not for calm rational layouts, nostalgic era looks or soft rounded fun (sibling styles: minimal Swiss, retro, playful)."
metadata:
  version: "1.0.1"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  variant-family: "ui-visual-style"
  variant: "brutalism"
  resources: "references/background.md"
  tags: "ui-visual-style, variant-brutalism, brutalism, neo-brutalism, brutalist-web-design, hard-shadow"
  example-task: "Turn an indie product landing page into a neo-brutalist design with thick borders and offset shadows that still passes WCAG AA."
---

# Apply the brutalist UI style
## When to use / not

Use for portfolios, indie products, editorial experiments, developer tools and campaigns that want attitude. Two flavors: raw brutalism (default HTML look, Times or monospace, almost no styling) and neo-brutalism (flat pastel or saturated fills, 2-4px black borders, hard offset shadows). Siblings: calm grid -> a minimal/Swiss style; era nostalgia (pixel, Y2K, synthwave) -> a retro style; soft rounded fun -> apply-playful-illustrative-ui-style.

## Tokens (neo-brutalism)

| Token | Value |
| --- | --- |
| Border | 3px solid #000 on every card, button, input |
| Shadow | box-shadow: 6px 6px 0 #000 (zero blur); pressed state 0 0 0 with translate(6px, 6px) |
| Radius | 0 (raw) or 6-8px (neo); never mix within one screen |
| Type | Bold grotesque or monospace, 700-900 for headings, 1rem+ body; oversized headings 48-96px |
| Color | #000/#fff plus 2-3 flat fills (e.g. #ffde59, #7dd3fc, #ff6b6b) behind black text |
| Spacing | Chunky: 16, 24, 32, 48; visible grid lines allowed |

```css
.card { background: #ffde59; border: 3px solid #000; box-shadow: 6px 6px 0 #000; padding: 24px; }
.btn { border: 3px solid #000; box-shadow: 4px 4px 0 #000; transition: transform .08s, box-shadow .08s; }
.btn:active { transform: translate(4px, 4px); box-shadow: 0 0 0 #000; }
.btn:focus-visible { outline: 3px solid #000; outline-offset: 4px; background: #fff; }
@media (prefers-reduced-motion: reduce) { .btn { transition: none; } }
```

## Contrast traps

- Put black text on bright fills, not white: white on #ff0000 is 4.0:1 and fails normal text (needs 4.5:1, SC 1.4.3); pure yellow #ffff00 text on white is 1.07:1. Pure blue #0000ff on white passes (8.6:1).
- The black border makes controls meet non-text contrast (SC 1.4.11) for free; keep it on inputs too.
- Links: keep underlines; color alone is not enough (SC 1.4.1).

## Structure and motion pitfalls

- Rotated, overlapping or absolutely positioned blocks must keep DOM order equal to reading order (SC 1.3.2) and must reflow at 320 CSS px (SC 1.4.10).
- Marquees and blinking text: anything moving longer than 5 seconds needs pause/stop (SC 2.2.2); nothing may flash more than 3 times per second (SC 2.3.1).
- Default-looking HTML is still real HTML: buttons are <button>, headings are headings.

## Anti-patterns

Brutalism as an excuse for broken focus, tiny text or missing states; random shadow offsets (pick one); mixing soft blurred shadows with hard ones; low-contrast neon on white.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
