---
name: implement-dark-mode
description: "use this when you add a dark theme to a site or web app: following the system preference with prefers-color-scheme, the color-scheme property, CSS custom properties or light-dark(), a manual toggle that persists without flashing, images and contrast in both themes. Not for general colour contrast rules or UI styles."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "frontend, dark-mode, css, theming, prefers-color-scheme, accessibility"
  example-task: "Add dark mode to a static blog that follows the OS setting and has a toggle."
---
# Implement dark mode

## When to use / not
- Use for light/dark theming in CSS.
- Not for contrast requirements in general (see meet-color-contrast-requirements) or visual styles (apply-*-ui-style).

## Steps
1. **Design tokens** as custom properties: `--bg`, `--text`, `--muted`, `--accent`, `--border`; never hard-code colours in components.
2. **Follow the system**:
   ```css
   :root { color-scheme: light dark; --bg:#fff; --text:#1a1a1a; }
   @media (prefers-color-scheme: dark) { :root { --bg:#121212; --text:#e6e6e6; } }
   ```
   Modern browsers also support `color: light-dark(#1a1a1a, #e6e6e6)` together with `color-scheme`.
3. **color-scheme** makes form controls and scrollbars match; also add `<meta name="color-scheme" content="light dark">`.
4. **Manual toggle** (light / dark / system): store the choice in localStorage and set `data-theme="light"` or `data-theme="dark"` on `<html>` via a tiny inline script in `<head>` before CSS renders; define explicit `:root[data-theme="light"]` and `:root[data-theme="dark"]` rules (including `color-scheme: light` / `dark` for native form controls and scrollbars) that override `@media (prefers-color-scheme)`.
5. **Colours for dark**: dark grey instead of pure black, slightly less saturated accents, elevation by lighter surfaces instead of shadows.
6. **Contrast**: check text contrast in both themes (at least 4.5:1 for normal text).
7. **Images and media**: note that `<picture media="(prefers-color-scheme: dark)">` follows the OS setting, not a `data-theme` toggle — for manual toggles swap dark/light assets via CSS/JS classes or use SVG with `currentColor`.
8. **Test opposing OS and toggle settings**: test light toggle on dark OS and dark toggle on light OS in dev tools; check focus outlines, native inputs, charts, code blocks and third-party embeds.

## Pitfalls
- Inverting everything with a filter breaks images and brand colours.
- Theme set only after hydration causes a visible flash.
- Forgetting the theme in emails, PDFs or embedded iframes.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
