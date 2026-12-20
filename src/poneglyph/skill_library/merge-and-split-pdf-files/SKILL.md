---
name: merge-and-split-pdf-files
description: "use this when you need to combine several PDF files into one, extract or delete pages, reorder pages, rotate pages or split a long PDF into parts, using tools such as qpdf, pdftk, Ghostscript or desktop PDF apps, while keeping bookmarks, links and page order correct. Not for converting documents to PDF or redacting content."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "office, pdf, merge, split, pages, qpdf"
  example-task: "Combine a cover letter PDF, a CV and two certificates into one application PDF in that order."
---
# Merge and split PDF files

## When to use / not
- Use for page-level operations on existing PDFs.
- Not for layout-preserving conversion (see convert-docx-to-pdf-without-layout-shifts) or making PDFs accessible (generate-accessible-pdf-documents).

## Command-line (qpdf)
- Merge: `qpdf --empty --pages cover.pdf cv.pdf cert1.pdf cert2.pdf -- out.pdf`
- Pick pages: `qpdf in.pdf --pages in.pdf 1-3,7,10-z -- part.pdf` (`z` = last page, `r1` = last, `r2` = second last)
- Rotate: `qpdf in.pdf out.pdf --rotate=+90:2-4`
- Split every n pages: `qpdf in.pdf out.pdf --split-pages=5` (creates out-01.pdf, …)
- Check a file: `qpdf --check in.pdf`

## Desktop apps
- macOS Preview: open both files, show thumbnails, drag pages between windows; export.
- LibreOffice Draw or free PDF tools can merge, but may lose form fields or signatures.

## Steps
1. Work on copies; keep originals.
2. Check each input opens and note page counts and orientation.
3. Merge in the intended order; then reorder/rotate if needed.
4. Verify: page count = sum of inputs, order, orientation, bookmarks, links, attachments.
5. Name the output clearly and keep the size reasonable (see compress step below if needed).

## Compress if the file is too large
- `gs -sDEVICE=pdfwrite -dPDFSETTINGS=/ebook -o small.pdf in.pdf` (Ghostscript) reduces image resolution; check quality afterwards.

## Pitfalls
- Digitally signed PDFs lose signature validity when changed.
- Encrypted PDFs must be decrypted first (only if you have the right to).
- Interactive form fields with the same name in merged files can overwrite each other.
- PDF/A compliance, accessibility tags and document bookmarks/outlines can be lost when merging with `qpdf --empty` or splitting files — verify and rebuild bookmarks if needed.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
