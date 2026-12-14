---
name: prepare-print-ready-pdfs
description: "use this when preparing a flyer, poster, menu, business card, label or brochure as a PDF for a commercial print shop or online printer: bleed and trim size, safe zone, crop marks, PDF/X-1a versus PDF/X-4, CMYK output intent, black builds and total ink limit, image resolution, minimum line weights, spot colours and a preflight check before upload. Not for digital-only, archival or accessible PDFs (generate-accessible-pdf-documents), Word-to-PDF font problems (convert-docx-to-pdf-without-layout-shifts) or sticker cut lines (prepare-cut-contour-files-for-print)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "print-production, print-pdf, bleed, crop-marks, pdf-x, cmyk, preflight, flyer, prepress, druckdaten, beschnitt"
  example-task: "Our bakery flyer in A5 comes back from the online printer with white edges and dull blue; set up the file so the reprint is right."
---

# Prepare print-ready PDFs

## When to use / not

Use for anything a press or digital printer will trim. The printer's data sheet always beats the defaults below: read it first (bleed, PDF standard, ICC profile, crop marks yes/no, ink limit, minimum line weight, spot colours). Siblings: cut lines for stickers -> prepare-cut-contour-files-for-print; office documents -> convert-docx-to-pdf-without-layout-shifts; screen or archival PDFs -> generate-accessible-pdf-documents.

## Geometry

| Item | Typical value |
| --- | --- |
| Page size | the final trimmed format (A5 = 148 x 210 mm). Do not enlarge the page to fake bleed |
| Bleed | 3 mm per side in most of Europe (0.125 in in the US; large format often 5-10 mm). A5 with bleed exports as 154 x 216 mm |
| Safe zone | text, logos, QR codes at least 3-5 mm inside the trim; more at folds and in the gutter of perfect-bound booklets |
| Frames | borders closer than about 5 mm to the trim look uneven because cutting tolerance is 1-2 mm |
| Crop marks | only if the printer asks; offset them by at least the bleed so they stay outside it |

Set bleed in the layout app (InDesign and Illustrator: Document Setup > Bleed; Affinity: Document Setup > Bleed) and tick "Use document bleed settings" when exporting, so the PDF gets a correct TrimBox and BleedBox. Backgrounds and images that touch the edge must extend to the bleed line.

## Colour

- Export CMYK with the printer's output intent. Common European profiles: PSO Coated v3 (FOGRA51) or ISO Coated v2 (FOGRA39) for coated stock, PSO Uncoated v3 (FOGRA52) for uncoated.
- Total ink limit: roughly 300-330% on coated sheet-fed offset, about 260-300% on uncoated; follow the data sheet.
- Large black areas: rich black such as C40 M30 Y30 K100. Small text and hairlines: 100% K only. Never use "registration" black (400%).
- Bright RGB greens, blues and oranges fall outside CMYK: soft-proof with the output profile before approving.
- Spot (Pantone) colours only when the job is ordered with that extra plate; otherwise convert to process. Check the Separations or Output preview for stray spot plates.
- White objects set to overprint disappear in print; black text may overprint.

## PDF standard

| Standard | What it allows | Pick when |
| --- | --- | --- |
| PDF/X-1a:2001 | PDF 1.3, CMYK and spot only, transparency flattened, fonts embedded | the printer asks for it or has an old workflow |
| PDF/X-4 | PDF 1.6, live transparency, ICC-based colour with an output intent, layers | the printer accepts it (most current RIPs); avoids flattening artefacts |

## Images, lines and type

- Effective resolution at final size about 300 ppi for photos (240 is the usual floor), 600-1200 ppi for 1-bit line art. Upscaling adds no detail.
- Lines at least 0.25 pt (about 0.1 mm), reversed (white on colour) lines and text thicker; body text not below 6 pt.
- QR codes: dark on light, quiet zone of 4 modules, size roughly a tenth of the scanning distance; test-scan the proof.

## Preflight before upload

1. Run the printer's preflight profile or a PDF/X profile (Acrobat Pro Preflight / Output Preview, or the layout app's live preflight).
2. Check: all fonts embedded (`pdffonts file.pdf` shows "emb yes"), page size = trim + 2 x bleed, no RGB or ICC mismatch for PDF/X-1a, ink coverage under the limit, effective resolution, no unwanted spot plates, overprint preview.
3. One PDF per job, single pages in reading order (no spreads unless asked), file name as the printer requests.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
