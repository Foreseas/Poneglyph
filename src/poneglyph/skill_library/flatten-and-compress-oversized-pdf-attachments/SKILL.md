---
name: flatten-and-compress-oversized-pdf-attachments
description: "use this when shrinking large PDF files for email or portal upload limits while preserving legible text and flattening form fields or annotations. Not for high-resolution prepress print masters or legally signed PDFs where modifying bytes invalidates digital signatures."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, pdf, compression, email, attachments"
  example-task: "Reduce a 42 MB scanned contract bundle to under 5 MB for an online government portal."
---
# Flatten and compress oversized PDF attachments

## When to use / not
- A portal or mail server rejects a PDF for size, or interactive annotations/layers render inconsistently across viewers.
- The PDF carries a cryptographic digital signature (PAdES/DocuSign) that breaks if re-saved, or requires 300+ DPI CMYK print output.

## Steps
1. Check whether the PDF has an active digital signature first; if signed, do NOT re-encode or split it (any modification invalidates the signature)—share the unaltered original via a secure download link instead.
2. Inspect what consumes the space (embedded uncompressed images, unused fonts, or hidden layers) using `pdfimages -list` or Acrobat Audit Space Usage.
3. Flatten interactive form fields and comments onto the page stream so recipients see identical rendered values across all PDF viewers.
4. Downsample color/grayscale images to 150 DPI (JPEG medium-high quality) for screen/portal reading and monochrome scans of receipts/records to 300 DPI using strictly lossless JBIG2 or CCITT Group 4 (never lossy JBIG2, which can substitute digits), leaving vector text untouched.
5. Open the output PDF and inspect small print, signatures, and tables at 150% zoom to confirm nothing became unreadable or clipped.

## Pitfalls
- Rasterizing vector text pages into images during compression, which destroys text searchability and blurs fine print.
- Over-compressing scanned IDs or receipts below 120 DPI so barcodes, dates, or decimals become illegible.
- Overwriting the original master file before visually inspecting every page of the compressed copy.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
