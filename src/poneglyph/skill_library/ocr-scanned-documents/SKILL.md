---
name: ocr-scanned-documents
description: "use this when a scanned PDF or photo of a document contains only images and you need searchable, selectable text: preparing scans, choosing OCR languages, running tools such as OCRmyPDF or Tesseract, checking recognition quality, and keeping the original look. Not for reading digital PDFs that already contain text."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "office, ocr, scanned-documents, text-recognition, pdf, search"
  example-task: "Make a 40-page scanned contract searchable and extract its text."
---
# OCR scanned documents

## When to use / not
- Use for image-only scans and photos of text.
- Not for PDFs that already have a text layer (try copying text first).

## Steps
1. **Check text quality page by page**: inspect extracted text (`pdftotext in.pdf -`) across pages, not just page 1 — hybrid scans (some pages text, some images) or garbled/corrupted OCR layers still need selective OCR (`--skip-text` for mixed PDFs, `--redo-ocr` for garbled layers).
2. **Scan quality**: 300 dpi for normal text, 400 dpi for small print; straight pages, good contrast, greyscale is fine.
3. **Pre-process** photos: crop, deskew, increase contrast.
4. **Run OCR** with OCRmyPDF (adds an invisible text layer to the PDF):
   - `ocrmypdf -l deu in.pdf out.pdf`
   - several languages: `-l deu+eng`
   - deskew and rotate automatically: `--deskew --rotate-pages`
   - skip pages that already have text: `--skip-text`; redo OCR: `--redo-ocr`
   - sidecar text file: `--sidecar out.txt`
5. **Tesseract alone** for images: `tesseract scan.png out -l deu pdf` or `txt`.
6. **Check quality**: search for known words, look at names, numbers, tables, umlauts; spot-check several pages.
7. **Keep the original** scan; OCR text is a layer, not a replacement.

## Pitfalls
- Handwriting, stamps and low-resolution faxes give poor results.
- Tables and multi-column layouts may come out in the wrong reading order.
- OCR mistakes in numbers (0/O, 1/l) — verify amounts manually.
- Language packs must be installed (e.g. `tesseract-ocr-deu`).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
