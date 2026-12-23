---
name: optimize-largest-contentful-paint
description: "Use this when a page's Largest Contentful Paint is slow (Core Web Vitals LCP above 2.5s at p75). Covers finding the LCP element, the four LCP sub-parts (TTFB, resource load delay, load duration, render delay), preload and fetchpriority, lazy-loading mistakes, image formats and sizing, and server/CDN caching."
metadata:
  version: "1.0.1"
  tags: "lcp, core-web-vitals, web-performance, fetchpriority, preload, image-optimization, ttfb"
  example-task: "Our product page LCP is 4.1s on mobile in CrUX; the LCP element is the hero image. Bring it under 2.5s."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Optimize largest contentful paint

## Decision table

| Situation | Do |
| --- | --- |
| High TTFB | cache HTML at the CDN (personalized pages: Cache-Control private), reduce server work, early hints / 103 |
| Hero image discovered late (CSS background, JS-rendered) | plain <img> in HTML or <link rel=preload as=image> |
| Image competes with other resources | fetchpriority="high" on the LCP image |
| Image too big | responsive srcset/sizes, AVIF/WebP, correct dimensions |

## Commands and code

```html
<link rel="preload" as="image" href="/hero-800.avif" imagesrcset="/hero-400.avif 400w, /hero-800.avif 800w" imagesizes="100vw">
<img src="/hero-800.avif" srcset="/hero-400.avif 400w, /hero-800.avif 800w" sizes="100vw"
     width="800" height="450" fetchpriority="high" alt="...">
<!-- never loading="lazy" on the LCP image -->
```

## Pitfalls

- loading=lazy on the hero image delays LCP significantly; lazy-load only below-the-fold images.
- Lab tests (Lighthouse) differ from field data (CrUX, RUM); optimize for p75 field data.
- Client-side rendered pages have render delay until JS runs; SSR or static HTML for the LCP content.
- Web fonts can be the LCP blocker for text LCP elements; see font loading.
