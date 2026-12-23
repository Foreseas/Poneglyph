---
name: reduce-cumulative-layout-shift
description: "Use this when a page jumps while loading (Core Web Vitals CLS above 0.1). Covers reserving space with width/height and aspect-ratio, ads and embeds slots, web font swaps, content injected above existing content, animations that shift layout, bfcache, and finding shifting elements with DevTools."
metadata:
  version: "1.0.0"
  tags: "cls, core-web-vitals, layout-shift, aspect-ratio, web-fonts, ads, web-performance"
  example-task: "Our article pages have CLS 0.32 from images, an ad slot and a cookie banner. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Reduce cumulative layout shift

## Decision table

| Situation | Do |
| --- | --- |
| Images and video | width and height attributes (browser computes aspect ratio) or CSS aspect-ratio |
| Ads, embeds, iframes | reserve min-height for the slot; do not collapse when empty |
| Banners and notices | overlay (position fixed) instead of pushing content, or reserve space |
| Font swap shifts | size-adjust / font metric overrides on the fallback font |

## Commands and code

```css
img, video { max-width: 100%; height: auto; }  /* with width/height attributes in HTML */
.ad-slot { min-height: 250px; }
.embed { aspect-ratio: 16 / 9; }
@font-face { font-family: 'Fallback'; src: local('Arial'); size-adjust: 104%; ascent-override: 92%; }
/* animate transform/opacity, not top/height */
```

## Pitfalls

- Shifts within 500ms after user input do not count; shifts from late-loading content do.
- Animating height, top or margin causes layout shifts; use transform.
- CLS counts for the whole page lifetime (session windows); infinite scroll and late widgets matter.
- Use the Performance panel Layout Shifts track or the web-vitals attribution build to find culprits.
