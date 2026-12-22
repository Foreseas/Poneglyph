---
name: redact-sensitive-data-in-pdfs
description: "use this when permanently removing personal data, account numbers, salaries, legal clauses or confidential figures from a PDF before sharing or publishing: using true redaction tools that strip underlying text/vectors, scrubbing hidden metadata/comments/attachments and verifying zero residual text. Not for blacking out text visually with rectangles."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "office, pdf, redaction, privacy, security, documents"
  example-task: "Permanently redact bank IBANs, birth dates and personal addresses from a 12-page PDF contract and verify no hidden text remains."
---
# Redact sensitive data in PDFs

## When to use / not
- Use for irreversibly removing sensitive text, images and metadata from PDF files prior to external distribution.
- Not for redacting application server logs (see redact-secrets-and-pii-in-logs) or adding visual annotations.

## Steps
1. **Never use black rectangles, highlighter shapes or white text overlays**: those leave the underlying text selectable, searchable and copy-pasteable in the PDF stream.
2. **Work on a copy** of the source file so you preserve the unredacted original safely offline.
3. **Use a true redaction engine and save a fresh garbage-collected PDF**: apply Acrobat Pro Redact, LibreOffice Draw/PDF redaction export, `pdf-redact-tools` or PyMuPDF (`fitz`) `add_redact_annot()` + `apply_redactions()` followed by saving a fresh non-incremental, garbage-collected file (`save(..., garbage=4, deflate=True, clean=True)`) so old objects are physically purged.
4. **Scrub non-visible PDF layers**: remove document metadata (Author, Title, Creator, XMP history), comments/annotations, hidden form fields, bookmarks, embedded attachments and incremental revision history.
5. **Rasterize as a defense-in-depth option for high-risk leaks**: if sharing externally under strict privacy requirements, render pages to flat images (e.g. 200–300 DPI PNG) after redaction and rebuild a fresh PDF (note: removes selectability/accessibility, so use only when appropriate).
6. **Verify text, images, objects and OCR safely**: inspect extracted text (`pdftotext`), embedded images/objects (`pdfimages` / `qpdf`), OCR layers and metadata (`pdfinfo`/`exiftool`)—read sensitive search patterns from a private file or stdin rather than passing secrets directly in shell command arguments (which leak into shell history and `ps` logs).
7. **Check adjacent context**: ensure unredacted totals, dates, barcodes/QR codes or headers cannot reconstruct the hidden value.

## Pitfalls
- Forgetting to redact QR codes, barcodes or bank-statement running balances that reveal the hidden transaction amount.
- Redacting in Word and exporting with Track Changes or document properties still embedded.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
