---
name: process-user-images-safely
description: "Use this when an app accepts and processes user images (avatars, photos, documents). Covers decompression bombs and pixel limits, EXIF orientation and metadata stripping (GPS privacy), format validation by content, ImageMagick policy restrictions, resizing in workers, and serving derived variants."
metadata:
  version: "1.0.1"
  tags: "image-processing, decompression-bomb, exif, imagemagick, pillow, uploads, privacy"
  example-task: "Users upload photos that appear rotated, leak GPS location in EXIF, and one 50000x50000 PNG crashed our workers. Make image processing safe."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Process user images safely

## Decision table

| Situation | Do |
| --- | --- |
| Pixel bombs | check dimensions from header before decoding (Pillow MAX_IMAGE_PIXELS, libvips limits) |
| Orientation | apply EXIF orientation (ImageOps.exif_transpose), then strip metadata |
| Format | detect from content, allow-list (jpeg, png, webp), re-encode to a canonical format |
| ImageMagick | restrictive policy.xml (disable MVG, MSL, URL, PS/PDF coders, set resource limits) or prefer libvips |

## Commands and code

```python
import warnings
from PIL import Image, ImageOps
Image.MAX_IMAGE_PIXELS = 40_000_000
warnings.simplefilter('error', Image.DecompressionBombWarning)
with Image.open(f, formats=['JPEG', 'PNG', 'WEBP']) as im:
    if im.format not in {'JPEG', 'PNG', 'WEBP'}: raise ValueError('type')
    im = ImageOps.exif_transpose(im)
    im.thumbnail((1024, 1024))
    im.convert('RGB').save(out, 'WEBP', quality=82)  # metadata not copied
```

## Pitfalls

- Pillow raises DecompressionBombError only above twice the limit and warns between; treat warnings as errors.
- Animated GIF/WebP frames multiply memory; limit frame count.
- SVG is XML with scripts and external references; rasterize in a sandbox or reject.
- Process in a separate worker with memory and time limits so one file cannot take down the web tier.
