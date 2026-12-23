---
name: archive-old-family-prints-and-slides-with-consistent-metadata
description: "use this when digitizing shoeboxes of old paper photographs, negatives, or 35 mm slides and needing preservation-grade scan resolution (600+ DPI / 2400+ DPI for film), clean file naming, embedded IPTC/EXIF dates and captions, and safe physical storage. Not for museum conservation of flaking glass plates."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "photography, archiving, scanning, preservation, metadata, family-history"
  example-task: "Digitize 300 family photo prints from 1965-1995 into archival master TIFF/PNGs and shareable JPEGs with embedded dates, locations, and people's names."
---
# Archive old family prints and slides with consistent metadata

## When to use / not
- Use before scanning family photo albums, loose prints, or 35 mm slides so you only have to do the physical work once.
- Not for fragile historic glass-plate negatives or stuck water-damaged albums (consult a professional photo conservator before prying stuck prints apart).

## Steps
1. **Sort and capture back-of-print notes BEFORE scanning:** group prints loosely by decade/event, handle by the edges with clean dry hands, and record handwritten dates, names, and locations written on the back (scan backs that have meaningful handwriting).
2. **Scan at preservation resolution once (master + access copies):** scan standard paper prints (10x15 cm / 4x6 in) at **600 PPI** (1200 PPI for tiny wallet prints) and 35 mm slides/negatives at **2400-4000 PPI** using a clean dust-free flatbed or dedicated film scanner; save lossless **TIFF** (or high-quality master) plus lightweight **sRGB JPEG** copies for family sharing.
3. **Use flat, sortable filenames and record uncertain dates cleanly:** use `YYYY-MM-DD_event-or-place_001.jpg` for known dates, and put uncertain years or date ranges (e.g., `c1970s`) in captions or date-range fields rather than inventing fake calendar dates.
4. **Embed IPTC/EXIF metadata carefully:** write exact EXIF `DateTimeOriginal` only for known dates (put uncertain years in IPTC captions/descriptions), add people/event keywords via DigiKam or ExifTool, and strip sensitive home/GPS location metadata from any copies shared publicly.
5. **Store digital copies 3-2-1 and box originals archivally:** keep 3 copies on 2 media types + 1 offsite/cloud backup, and store paper originals in acid-free, lignin-free PAT-certified archival boxes in a cool, dry interior closet (never damp basements or hot attics).

## Pitfalls
- Scanning irreplaceable prints at 150-200 DPI into heavy-compression JPEGs — forces you to re-scan everything years later when enlarging or restoring.
- Forcing prints off sticky album pages — photograph stuck originals in place rather than prying or sawing behind fragile emulsion, and consult a photo conservator if physical removal is required.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
