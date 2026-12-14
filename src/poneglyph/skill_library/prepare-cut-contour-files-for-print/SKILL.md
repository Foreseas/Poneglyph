---
name: prepare-cut-contour-files-for-print
description: "use this when preparing stickers, labels, decals or sticker sheets for a printer with a cutting plotter or die: the cut line as a separate vector path on a named spot colour (for example CutContour), overprint, kiss cut versus through cut, offset and bleed around the shape, minimum corner radius and detail size, white ink for clear vinyl, and how to keep the spot colour in the exported PDF. Not for general flyer or poster print files (prepare-print-ready-pdfs)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "print-production, sticker, cut-contour, dieline, kiss-cut, die-cut, cutting-plotter, spot-colour, konturschnitt, aufkleber"
  example-task: "Set up a sheet of six round logo stickers so the print shop's plotter cuts each one cleanly around the artwork."
---

# Prepare cut contour files for print

## When to use / not

Use when a plotter or die cuts the printed shape. Read the printer's template first: the exact spot colour name, stroke weight, offset and bleed they expect. Sibling for everything that is only trimmed straight -> prepare-print-ready-pdfs.

## The cut line

| Rule | Why |
| --- | --- |
| One closed vector path per cut, stroke only, no fill | the RIP turns the path into a knife or laser move |
| Stroke in a spot colour swatch named exactly as the printer says (often CutContour; others use Thru-cut, KissCut or Dieline), displayed as 100% magenta | the RIP finds the line by name; a CMYK magenta line gets printed instead of cut |
| Stroke set to overprint, thin (about 0.25 pt) | otherwise it knocks a white gap into the artwork |
| Own top layer named after the swatch | easy to check and to hide in proofs |
| Kiss cut (through the vinyl, not the backing) for stickers on a sheet; through cut for the sheet outline or single die-cut stickers | ask which the product uses; mixing them needs two named spot colours |

## Shape rules

- Offset the cut line 1.5-3 mm outside the artwork for a border, or let the artwork run 1.5-2 mm past the cut line (bleed) for full-bleed stickers.
- Keep text and important details at least 2-3 mm inside the cut.
- Round sharp inner corners (radius of about 1 mm or more) and avoid gaps narrower than 2-3 mm; tiny islands peel off or tear.
- Merge overlapping offset paths into one outline (Pathfinder Unite) so the knife does not cut through the sticker.

## Illustrator steps

1. Select the artwork, Object > Path > Offset Path (for example 2 mm, round joins); for raster art, Image Trace or a clipping path first.
2. Pathfinder > Unite, remove the fill, stroke with the spot swatch (Swatch Options: Color Type = Spot, 0/100/0/0).
3. Attributes panel: Overprint Stroke. Move the path to the cut layer.
4. Export PDF/X-4 (or the printer's preset) without converting spot colours to process; in Acrobat Output Preview confirm a separate plate with the cut colour name.

Inkscape: Path > Linked Offset or Outset, then follow the printer's instructions for naming the cut colour (Inkscape has no native spot swatches). Affinity: create the swatch as a spot colour in the swatch options.

## Clear or coloured vinyl

White ink under the artwork goes on another named spot layer (often White or RDG_WHITE), sized to the artwork or slightly inset; ask whether the printer wants it as a separate page or layer.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
