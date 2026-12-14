---
name: apply-glassmorphism-ui-style
description: "use this when a UI should use glassmorphism or frosted-glass panels: translucent layers with backdrop-filter blur over photos, gradients or video, thin light borders, layered depth. Covers blur, tint, border and shadow values, browser support and fallbacks, worst-case contrast behind glass, reduced transparency and performance. Not for soft extruded surfaces or dense data screens (sibling styles: neumorphism, data-dense dashboard)."
metadata:
  version: "1.0.1"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 16/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  variant-family: "ui-visual-style"
  variant: "glassmorphism"
  resources: "references/background.md"
  tags: "ui-visual-style, variant-glassmorphism, glassmorphism, frosted-glass, backdrop-filter, translucent-ui"
  example-task: "Design a frosted-glass navigation bar and modal over a photo background that stays readable and has an opaque fallback."
---

# Apply the glassmorphism UI style
## When to use / not

Use for floating layers over rich backgrounds: navigation bars, modals, popovers, hero cards, media controls. Glass needs something colorful behind it; on flat white it is invisible. Siblings: same-color soft extrusion -> apply-neumorphic-ui-style; dense tables -> apply-data-dense-dashboard-ui-style; Android-style system -> a Material 3 style.

## Tokens

| Token | Value |
| --- | --- |
| Blur | backdrop-filter: blur(12px-20px) saturate(140%-180%) |
| Tint | Light glass rgba(255,255,255,.15-.30); dark glass rgba(17,25,40,.55-.75) |
| Border | 1px solid rgba(255,255,255,.25-.35) (top edge can be brighter) |
| Radius | 12-24px |
| Shadow | 0 8px 32px rgba(0,0,0,.25) |
| Layers | At most 2 glass levels on screen; never glass inside glass |

```css
.glass { background: rgba(17,25,40,.6); border: 1px solid rgba(255,255,255,.3);
  border-radius: 16px; box-shadow: 0 8px 32px rgba(0,0,0,.25);
  -webkit-backdrop-filter: blur(16px) saturate(160%); backdrop-filter: blur(16px) saturate(160%); }
@supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
  .glass { background: rgba(17,25,40,.92); } }
@media (prefers-reduced-transparency: reduce) { .glass { background: rgb(17,25,40); backdrop-filter: none; } }
@media (forced-colors: active) { .glass { border-color: CanvasText; } }
```

## Support and fallback

- backdrop-filter is Baseline 2024 (all current engines since September 2024); keep the -webkit- prefix for older Safari and always define an opaque fallback background that is readable alone.
- prefers-reduced-transparency has limited availability (not Baseline): treat it as an enhancement, not the only way to get an opaque mode.

## Contrast on glass

- Measure text contrast against the worst background pixel that can appear behind the panel (lightest area for white text, darkest for dark text), not against the tint color alone (SC 1.4.3, 4.5:1). If imagery varies, raise tint opacity or add a scrim layer until the worst case passes.
- The 1px light border is decorative; a glass button or input needs another 3:1 cue (fill, solid border or text label) under SC 1.4.11.
- Focus ring must be visible on glass and on the background: use a two-tone ring (outline #fff plus box-shadow 0 0 0 4px #000).

## Performance and anti-patterns

Blur is expensive: avoid on large scrolling regions, many simultaneous cards or animated backgrounds on low-end devices. Anti-patterns: body text paragraphs on glass, white glass on white page, stacked blurs, animating the blur radius.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
