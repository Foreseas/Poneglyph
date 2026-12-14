# Background: print-ready PDFs

## Notes
PDF/X is a family of ISO subsets of PDF for blind exchange of print data: everything needed to print is inside the file (fonts, images, an output intent naming the target printing condition) and things that break reproduction are forbidden. PDF/X-1a requires CMYK/spot only and flattened transparency; PDF/X-4 keeps live transparency and colour-managed content and is the better default when the printer's RIP supports it. Printing conditions such as FOGRA39 and FOGRA51 are characterisation data for ISO 12647-2 offset printing; the matching ICC profiles are ISO Coated v2 and PSO Coated v3.

Tools like Canva or Word cannot always produce a real BleedBox. Canva has a "crop marks and bleed" option on its print PDF export; Word has none, so a Word layout must be rebuilt in a layout app or the page enlarged by the bleed with the printer's agreement.

## Result format
A short spec block (trim, bleed, safe zone, profile, PDF standard), the export settings for the user's app, and a preflight checklist with pass/fail per item.

## Failure cases
- No data sheet available: use 3 mm bleed, PDF/X-4 with PSO Coated v3 for coated or PSO Uncoated v3 for uncoated paper, and ask the printer to confirm before paying.
- Printer rejects transparency: export PDF/X-1a and check the flattened result at 400% zoom for stitching lines.
- Low-resolution logo only: ask for a vector version (SVG, EPS, PDF, AI) instead of upscaling.

## Sources (checked 2026-12-14)
- ISO 15930-1 (PDF/X-1a) and ISO 15930-7 (PDF/X-4), summaries by the PDF Association and Ghent Workgroup.
- ISO 12647-2 and Fogra characterisation data (FOGRA39, FOGRA51, FOGRA52).
- Adobe InDesign and Illustrator help: Document setup bleed, Export to Adobe PDF (Marks and Bleeds), Acrobat Output Preview and Preflight.
- Poppler pdffonts manual.
