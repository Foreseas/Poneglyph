# Background: responsive images

## Notes
The HTML standard selects a candidate from srcset using the sizes value and the device pixel ratio; the browser may also consider network conditions. Native lazy loading (loading="lazy") defers offscreen images; applying it to the LCP image delays it. Priority hints (fetchpriority) and responsive preloads (imagesrcset, imagesizes on link rel=preload) are supported in current Chromium, Firefox and Safari releases. AVIF usually compresses photos smaller than WebP and JPEG at similar quality but encodes slower.

## Result format
Rewritten markup for each image type on the page, the width ladder and formats to generate, and a before/after check (transferred bytes per image on a phone viewport, LCP element and its load delay).

## Failure cases
- CMS generates only one size: add an image service or build step that creates the width ladder.
- Images inside JavaScript carousels: only the first slide should load eagerly; others lazy.
- Art-directed crops with different aspect ratios: give each source its own width and height attributes (supported on source elements in current browsers).

## Sources (checked 2026-12-14)
- WHATWG HTML Standard: img, srcset, sizes, picture, loading attribute.
- MDN: Responsive images; fetchpriority; link rel=preload with imagesrcset.
- web.dev guidance on image performance, lazy loading and LCP.
