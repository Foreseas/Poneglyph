---
name: apply-neumorphic-ui-style
description: "use this when a UI should use neumorphism (soft UI): controls extruded from or pressed into a same-color background with paired light and dark shadows. Covers base colors, dual shadow values, pressed states, and the fixes that make low-contrast soft UI pass WCAG non-text contrast, state indication and forced-colors mode. Not for translucent blurred layers or Material component systems (sibling styles: glassmorphism, Material 3)."
metadata:
  version: "1.0.1"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  variant-family: "ui-visual-style"
  variant: "neumorphism"
  resources: "references/background.md"
  tags: "ui-visual-style, variant-neumorphism, neumorphism, soft-ui, extruded-ui, inset-shadow"
  example-task: "Build a neumorphic smart-home control panel whose toggles and sliders still meet non-text contrast and show state without shadows."
---

# Apply the neumorphic UI style
## When to use / not

Use sparingly for small, low-density surfaces: music or smart-home controls, wellness or timer apps, single dashboards with few controls, decorative containers. Avoid for forms, data-heavy or accessibility-critical products. Siblings: translucent layers -> apply-glassmorphism-ui-style; standard app components -> a Material 3 style; calm flat -> a minimal/Swiss style.

## Tokens

| Token | Value |
| --- | --- |
| Base | One mid-light surface, e.g. #e0e5ec; elements share the background color |
| Raised | box-shadow: 9px 9px 16px rgb(163 177 198 / .6), -9px -9px 16px rgb(255 255 255 / .5) |
| Pressed | inset 6px 6px 10px rgb(163 177 198 / .6), inset -6px -6px 10px rgb(255 255 255 / .5) |
| Radius | 12-20px cards, full for knobs and toggles |
| Text | #3d4852 on #e0e5ec (7.4:1); muted text no lighter than #5a6470 |
| Accent | One saturated color for primary action and "on" state, e.g. #2563eb with white text (5.2:1) |

## The contrast problem and fixes

Soft shadows are about 1.3:1-1.7:1 against the base (#a3b1c6 on #e0e5ec is 1.72:1). When the shadow is the only thing that shows where a control is, it fails WCAG 2.2 SC 1.4.11 (3:1 for visual information needed to identify components and states).

1. Give every interactive control a second cue: a 1px border at 3:1 (e.g. #7a8597 is 2.95:1, so go darker such as #6b7585), a visible label or icon at 3:1, or an accent fill.
2. Never show on/off or selected only through raised vs pressed: add color fill, a check or text, and aria-pressed / aria-checked.
3. Muted text from popular soft-UI palettes (#6b7280 on #e0e5ec is 3.82:1) fails 4.5:1 body text; darken it.
4. Forced colors removes box-shadows, so controls vanish: add border: 1px solid transparent, which becomes visible in forced-colors mode.
5. Focus: 2-3px solid accent outline with offset; a deeper shadow is not a focus indicator.

```css
.soft { background: #e0e5ec; border-radius: 16px; border: 1px solid transparent;
  box-shadow: 9px 9px 16px rgb(163 177 198 / .6), -9px -9px 16px rgb(255 255 255 / .5); }
.toggle[aria-pressed="true"] { background: #2563eb; color: #fff; box-shadow: inset 4px 4px 8px rgb(0 0 0 / .25); }
.soft:focus-visible { outline: 3px solid #2563eb; outline-offset: 3px; }
@media (prefers-contrast: more) { .soft { border-color: #4a5564; } }
```

## Anti-patterns

Neumorphic text inputs without borders; dark-mode neumorphism with near-black shadows on near-black base; disabled and enabled states that differ only in shadow depth; mixing neumorphic and flat cards randomly.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
