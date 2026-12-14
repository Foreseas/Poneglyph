---
name: serve-responsive-images-efficiently
description: "use this when adding or fixing images on a website: srcset and sizes so phones do not download desktop images, art direction and AVIF/WebP with JPEG fallback, width and height to reserve space, lazy loading without delaying the main image, fetchpriority and preload for the hero image, compression quality, SVG for logos and icons, and stripping location metadata. Not for general Largest Contentful Paint tuning (optimize-largest-contentful-paint) or layout shift work beyond images (reduce-cumulative-layout-shift)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "web-performance, images, responsive-images, srcset, sizes, picture, avif, webp, lazy-loading, fetchpriority, frontend"
  example-task: "Product pages load a 3000 px wide JPEG on phones and the hero image appears late; rewrite the image markup and pick formats."
---

# Serve responsive images efficiently

## When to use / not

Use for content images in HTML. Siblings: overall LCP work -> optimize-largest-contentful-paint; shifts from fonts and ads -> reduce-cumulative-layout-shift.

## Markup patterns

| Case | Markup |
| --- | --- |
| Same image, different widths | `<img src="p-800.jpg" srcset="p-400.jpg 400w, p-800.jpg 800w, p-1600.jpg 1600w" sizes="(min-width: 1024px) 33vw, 100vw" width="1600" height="1200" alt="...">` |
| Fixed display size (logo, avatar) | `srcset="a-64.png 1x, a-128.png 2x"` |
| Different crop per breakpoint (art direction) | `<picture>` with `<source media="..." srcset="...">` |
| Modern formats with fallback | `<picture><source type="image/avif" srcset="..."><source type="image/webp" srcset="..."><img src="x.jpg" ...></picture>` |

- With `w` descriptors, `sizes` is required in practice: without it the browser assumes 100vw and picks images that are too large for narrow columns.
- `sizes` describes the rendered CSS width, not the file width; keep it in sync with the layout.
- Always set `width` and `height` (intrinsic ratio) plus CSS `max-width: 100%; height: auto;` so space is reserved.
- Offer widths up to about 2x the largest displayed size; above that only bytes grow.

## Loading priority

- `loading="lazy"` for images below the fold; never on the hero or likely LCP image.
- Hero image: `fetchpriority="high"` on the img; if it is discovered late (CSS background, JS), preload with `<link rel="preload" as="image" imagesrcset="..." imagesizes="...">`.
- CSS background images do not lazy-load natively and are discovered late; use an img for meaningful content.

## Encoding

- Photos: AVIF (quality about 50-65) or WebP (about 75-80) with JPEG fallback (about 75-85, progressive). Check visually at 100% zoom; text and sharp edges need higher quality.
- Logos, icons, diagrams: SVG (optimised) or PNG for screenshots; never JPEG for text.
- Strip EXIF/GPS metadata from user and staff photos before publishing.
- Image CDNs that choose the format by the Accept header must send `Vary: Accept` (or use format-specific URLs) so caches do not serve AVIF to browsers that cannot decode it.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
