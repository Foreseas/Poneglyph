# Embed fonts and check bleed margins before sending print PDFs: background

## Notes
Commercial print shops run automated preflight checks, and fixing bleed, resolution, and font embedding before upload avoids costly reprints.

## Result format
A print-ready PDF/X file with verified embedded fonts, 300 PPI artwork, proper bleed/safe zones, and printer-compliant color space.

## Failure cases
- A font license restricts embedding: check whether the license permits converting to outlines—if conversion is prohibited, replace the font with an open-license or properly licensed print-embeddable equivalent.
- Online proof shows a thin white border on one side: background element stopped at the trim box instead of extending to the bleed box.

## Sources (checked 2026-12-23)
- ISO 15930 (PDF/X) Overview — PDF Association (https://pdfa.org/pdfx-in-a-nutshell/)
- Adobe Print Guide: PDF/X Export, Color Management & Font Embedding (https://helpx.adobe.com/content/dam/help/en/indesign/pdf/CS6_PrintGuide.pdf#page=47)
