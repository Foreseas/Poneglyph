---
name: convert-docx-to-pdf-without-layout-shifts
description: "use this when a Word or DOCX document must become a PDF that looks exactly like the original, or a PDF export shows wrong fonts, shifted lines, changed page breaks, missing pages or visible comments: font embedding and font licences, Save as PDF options including PDF/A, avoiding print-to-PDF drivers and online converters, LibreOffice headless conversion with metric-compatible fonts, and how to verify the result. Not for print-shop files with bleed (prepare-print-ready-pdfs) or generated accessible PDFs (generate-accessible-pdf-documents)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "office, docx, pdf-export, font-embedding, pdf-a, libreoffice, font-substitution, schriftart, pdf-konvertieren"
  example-task: "Our CV in Word looks fine on my laptop but the PDF from the shared PC has different line breaks and a two-page overflow; make the PDF match."
---

# Convert DOCX to PDF without layout shifts

## When to use / not

Use when layout fidelity matters: CVs, contracts, forms, theses, anything with a page limit. Siblings: print shop files -> prepare-print-ready-pdfs; tagged accessible PDFs from HTML -> generate-accessible-pdf-documents.

## Why the layout moves

| Cause | Symptom | Fix |
| --- | --- | --- |
| Font missing on the converting machine | other font, longer lines, extra pages | convert where the fonts are installed, or embed fonts in the DOCX first |
| Font licence forbids embedding | Word silently substitutes or rasterises | use a font that allows embedding, or the "bitmap text" option |
| Different app or version (LibreOffice, Word online, Pages) | spacing, tables, text boxes shift | convert with desktop Word, or install metric-compatible fonts |
| Layout depends on the printer driver (compatibility option "use printer metrics") | page breaks change per PC | set the same default printer or turn the option off in Options > Advanced > Layout options |
| Stale fields | wrong TOC page numbers, old dates | refresh all fields (Ctrl+A, F9) before export |
| Markup still shown | comments and tracked changes in the PDF | accept/reject changes, or choose "Document" instead of "Document showing markup" in the export options |

## Recommended route (Word desktop)

1. Open on the machine that has every font used (File > Info or the font list; check theme fonts +Body/+Headings).
2. If the DOCX travels to another PC first: File > Options > Save > "Embed fonts in the file" (untick "Do not embed common system fonts" if the other PC may lack them).
3. File > Save As (or Export) > PDF > Options: tick "ISO 19005-1 compliant (PDF/A)" for archive-safe embedding, keep "Document structure tags for accessibility" and "Create bookmarks using headings", set "Document" not "Document showing markup".
4. Avoid the "Microsoft Print to PDF" printer: it depends on the driver, drops links, bookmarks and tags.
5. Word for Mac: choose "Best for printing" when exact fonts matter; the online "best for electronic distribution" option converts on a server that may not have your custom fonts.

## Headless or server conversion

`soffice --headless --convert-to pdf --outdir out file.docx`. Install the real fonts, or metric-compatible ones (Carlito for Calibri, Caladea for Cambria, Liberation Sans/Serif/Mono for Arial, Times New Roman, Courier New). Check what will be used: `fc-match Calibri`. Without these, line breaks and page counts change.

## Verify every time

- `pdffonts file.pdf`: every font listed with "emb yes"; names are the intended fonts, no unexpected fallback such as DejaVu.
- Same page count as Word's status bar; compare the first and last page and every page with a table or image side by side.
- Click links and the TOC; search for a word to confirm text is selectable (not rasterised).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
