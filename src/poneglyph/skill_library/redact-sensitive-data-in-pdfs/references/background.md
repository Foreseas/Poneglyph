# Redact sensitive data in PDFs: background

## Notes
Countless public data leaks happened because someone drew black boxes over PDF text instead of stripping the underlying character objects.

## Result format
Redaction checklist, command/tool workflow, and verification report (text-extraction grep result + metadata dump confirmation).

## Failure cases
- Scanned PDF has an invisible OCR text layer underneath the image: true redaction or rasterize-and-rebuild must wipe both the pixels AND the hidden OCR text stream.
- File size balloons after rasterizing: use JBIG2/CCITT for black-and-white text pages or 150–200 DPI JPEG compression for color pages, then re-verify.

## Sources (checked 2026-12-20)
- NSA / CISA, Redacting with Confidence — How to Safely Publish Sanitized Reports (media.defense.gov)
- Adobe, Removing sensitive content from PDFs (helpx.adobe.com)
- Primary guidance reference: https://pymupdf.readthedocs.io/en/latest/classes/page/redaction.html
