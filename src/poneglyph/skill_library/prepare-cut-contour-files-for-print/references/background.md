# Background: cut contour files

## Notes
Printer-cutters and cutting RIPs separate printing from cutting by colour name, not by colour value. The widely used convention is a spot colour named CutContour, but names are vendor- and shop-specific, and the match is often case- and spelling-sensitive. Overprint keeps the cut line from changing the printed artwork, because a non-overprinting spot stroke would knock out the colours under it.

Kiss cutting cuts the face material only, leaving the liner intact (sticker sheets, roll labels). Through cutting (die cut) cuts face and liner (single shaped stickers).

## Result format
The cut spec (spot name, stroke, offset, bleed, cut type), the steps for the user's app and a checklist: one closed path per shape, overprint on, spot plate visible in output preview, details inside the safe margin.

## Failure cases
- Printer offers automatic contour generation: still send artwork with bleed; their offset may differ.
- Raster artwork with soft edges or shadows: trace a simplified outline and keep the shadow inside the cut or extend it into the bleed.
- The PDF shows no cut plate: the swatch was process, not spot, or the exporter converted spots; fix the swatch and re-export.

## Sources (checked 2026-12-14)
- Adobe Illustrator help: Offset Path, Pathfinder, spot colours, overprint (Attributes panel).
- Roland DG VersaWorks documentation on the CutContour spot colour for print-and-cut.
- Printer data sheets for sticker products (common rules: 0.25 pt stroke, overprint, 1.5-3 mm offset); prefer the specific shop's sheet.
