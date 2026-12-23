---
name: embed-fonts-and-check-bleed-margins-before-sending-print-pdfs
description: "use this when exporting a flyer, brochure, book cover, business card, or poster to PDF for a commercial print shop and needing embedded fonts, 300 DPI images, CMYK color, and proper 3 mm bleed and safe margins. Not for screen-only web PDFs."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, pdf, printing, prepress, design, typography"
  example-task: "Preflight an A5 event flyer PDF before uploading to an online print shop so text never clips at the trim edge and fonts do not substitute."
---
# Embed fonts and check bleed margins before sending print PDFs

## When to use / not
- Use before uploading any PDF to a commercial print service or copy shop where edge-to-edge backgrounds, exact typography, or color fidelity matter.
- Not for office laser-printer handouts or digital-only web PDFs (where RGB and smaller file size are preferable).

## Steps
1. **Confirm the printer's exact spec sheet:** check required trim size, bleed width (typically 3 mm / 0.125 in on all sides), safe margin (3–5 mm inside trim), and the printer's accepted **PDF/X preset and color workflow** (e.g., `PDF/X-1a`, `PDF/X-4`, CMYK vs. color-managed RGB where accepted).
2. **Extend background colors and edge photos all the way to the bleed edge** so tiny guillotine trim tolerances never leave thin white slivers along the border; keep all text and logos inside the safe margin.
3. **Check raster image resolution and follow the printer's color workflow:** verify photos are at least 300 PPI at final print dimensions, and either convert to the printer's specified CMYK ICC profile (e.g., FOGRA39 / GRACoL) or keep ICC-tagged managed RGB if your printer's `PDF/X-4` workflow requests it.
4. **Embed all fonts (checking license rights before outlining):** export with the printer's accepted PDF/X preset and *Embed all fonts* enabled, then inspect *Document Properties -> Fonts* to confirm every font is `Embedded` or `Embedded Subset` (check font license terms before converting to outlines; replace restricted fonts if conversion is prohibited).
5. **Run a final visual check at 100% and 400% zoom:** confirm crop marks (if requested) sit outside the bleed, thin lines are >=0.25 pt, and body text uses pure 100% K black rather than 4-color rich black.

## Pitfalls
- Using 4-color rich black (`C70 M60 Y60 K100`) for small body text — tiny plate misregistration makes small text look blurry.
- Forgetting to embed a custom font, causing the print RIP to silently substitute Courier or Arial.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
