# Compress images for the web: background

## Notes
Modern formats can reduce size significantly. Browser support: WebP widely supported; AVIF supported in current major browsers with fallbacks for older ones.

## Result format
Compressed images, before/after sizes, format choice and quality notes.

## Failure cases
- Artefacts: raise quality or use better encoder.
- Transparency lost: use PNG/WebP/AVIF.
- Colour shifts: keep colour profile or convert to sRGB.

## Sources (checked 2026-12-18)
- web.dev, image optimization and use WebP/AVIF (web.dev)
- ImageMagick documentation (imagemagick.org)
- Google WebP documentation (developers.google.com/speed/webp)
