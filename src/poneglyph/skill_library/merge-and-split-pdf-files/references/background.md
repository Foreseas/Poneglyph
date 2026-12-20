# Merge and split PDF files: background

## Notes
qpdf is an open-source tool for structural PDF transformations; it copies pages without re-rendering, so quality is preserved. Ghostscript rewrites content and can change quality.

## Result format
The output PDF(s), plus a short check list: input files and page counts, output page count, order verified, signatures/forms noted.

## Failure cases
- qpdf reports errors: run `qpdf --check` to inspect the issue and re-export a clean PDF from the original source application.
- Output unexpectedly large: compress with Ghostscript or reduce image size at the source.
- Password-protected input: ask the owner for the password; do not try to break protection.

## Sources (checked 2026-12-18)
- qpdf manual (qpdf.readthedocs.io)
- Ghostscript documentation, pdfwrite device (ghostscript.readthedocs.io)
- Apple Support, combine or rearrange PDFs in Preview (support.apple.com)
