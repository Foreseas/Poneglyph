---
name: meet-color-contrast-requirements
description: "Use this when checking or fixing text and UI contrast for WCAG 2.2 AA (and design tokens). Covers 4.5:1 for normal text, 3:1 for large text and UI components/focus indicators, measuring with tools, contrast on images and gradients, disabled states, dark mode, and APCA status."
metadata:
  version: "1.0.1"
  tags: "color-contrast, wcag, accessibility, design-tokens, dark-mode, a11y, contrast-ratio"
  example-task: "Our brand gray #9AA0A6 on white is used for body text and input borders; an audit flagged it. Fix the palette to WCAG AA."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Meet color contrast requirements

## Decision table

| Situation | Do |
| --- | --- |
| Body text < 18pt (24px) or < 14pt bold | contrast at least 4.5:1 |
| Large text | 3:1 |
| Input borders, icons, focus rings, chart lines needed to understand UI | 3:1 against adjacent colors (1.4.11) |
| Text over images | solid or semi-opaque backdrop, test the worst spot |

## Commands and code

```bash
# WCAG contrast ratio (relative luminance): #9AA0A6 on #FFFFFF -> ~2.6:1, fails
# #5F6368 on white ~6.0:1 passes AA
# axe in CI: npx @axe-core/cli http://localhost:3000 --tags wcag2aa
# DevTools: inspect element > color picker shows contrast ratio and AA/AAA lines
```

## Pitfalls

- Disabled controls are exempt from contrast requirements, but placeholder text that conveys info is not.
- APCA (WCAG 3 draft) is not a conformance requirement yet; meet WCAG 2.x ratios for compliance.
- Opacity on text changes effective contrast; compute on the rendered color.
- Dark mode needs its own check; inverted palettes often fail for mid grays.
