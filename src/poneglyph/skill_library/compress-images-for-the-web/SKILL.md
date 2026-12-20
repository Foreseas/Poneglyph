---
name: compress-images-for-the-web
description: "use this when reducing image file sizes for web apps, emails or docs: choosing formats such as JPEG, PNG, WebP, AVIF and SVG, resizing to display dimensions, lossy versus lossless compression, quality settings, removing metadata, command-line tools like ImageMagick, cwebp and oxipng, and checking visual quality. Not for responsive image markup or serving images efficiently."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "media, image-compression, web-performance, webp, avif, optimization"
  example-task: "Compress 30 product photos for a website while keeping good quality."
---
# Compress images for the web

## Choose format
| Format | Best for |
|---|---|
| JPEG | photos |
| PNG | graphics with transparency, sharp edges |
| WebP | photos and graphics, smaller than JPEG/PNG |
| AVIF | best compression, slower encoding, good support in modern browsers |
| SVG | logos, icons, illustrations |

## Steps
1. **Resize without upscaling** to the largest displayed size (e.g. `1600x>` in ImageMagick so smaller originals are never enlarged); do not upload camera originals.
2. **Apply orientation and convert to sRGB before stripping metadata** (e.g. `-auto-orient -colorspace sRGB -strip`), otherwise stripping EXIF/ICC profiles can rotate photos or shift wide-gamut colours.
3. **Compress**:
   - JPEG: `magick in.jpg -auto-orient -resize '1600x>' -colorspace sRGB -quality 80 -strip out.jpg`
   - WebP: `cwebp -q 80 in.jpg -o out.webp`
   - AVIF: `avifenc --min 20 --max 32 in.png out.avif` (or encoder equivalents)
   - PNG lossless: `oxipng -o 4 in.png`
4. **Check quality** visually at 100 %; compare sizes.
5. **Automate** in build pipelines; keep originals.
6. **Serve** with responsive sizes (see serve-responsive-images-efficiently).

## Pitfalls
- Recompressing JPEGs repeatedly.
- Converting photos to PNG (large).
- Over-compression causing artefacts.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
