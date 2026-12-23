---
name: load-web-fonts-efficiently
description: "Use this when web fonts delay text rendering, cause invisible text or layout shifts, or add large downloads. Covers font-display choices, preloading critical fonts with crossorigin, subsetting and unicode-range, variable fonts, self-hosting vs third-party, and fallback metric overrides."
metadata:
  version: "1.0.1"
  tags: "web-fonts, font-display, preload, font-subsetting, variable-fonts, fout, web-performance"
  example-task: "Our site loads 6 font files from Google Fonts; text is invisible for 2s on slow networks and jumps when fonts load. Fix font loading."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Load web fonts efficiently

## Decision table

| Situation | Do |
| --- | --- |
| Body text | font-display: swap plus metric-matched fallback |
| Logos/icons | font-display: block |
| Critical font file | <link rel=preload as=font type=font/woff2 crossorigin> |
| Many weights | one variable font file |
| Large character sets | subset (pyftsubset, glyphhanger) and unicode-range splitting |

## Commands and code

```css
@font-face {
  font-family: 'Inter';
  src: url('/fonts/inter-var-latin.woff2') format('woff2');
  font-weight: 100 900;
  font-display: swap;
  unicode-range: U+0000-00FF, U+0131, U+0152-0153;
}
/* <link rel="preload" href="/fonts/inter-var-latin.woff2" as="font" type="font/woff2" crossorigin> */
```

## Pitfalls

- Font preloads without crossorigin are fetched twice.
- Preloading every font wastes bandwidth on resources the page may not use.
- Third-party font CSS adds DNS, TLS and a render-blocking request; self-hosting is usually faster since browsers partition caches anyway.
- Check font licenses before self-hosting or subsetting.
