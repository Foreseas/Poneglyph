# Flatten and compress oversized PDF attachments: background

## Notes
Ghostscript (`gs -sDEVICE=pdfwrite -dPDFSETTINGS=/ebook`) and `qpdf` provide deterministic offline compression without uploading sensitive documents to third-party web compressors.

## Result format
Compressed PDF under the target MB threshold, original master retained, verified page count and legibility at 150% zoom.

## Failure cases
- File stays large after Ghostscript `/ebook`—check for huge embedded ICC profiles or attached files (`pdfdetach -list`) and strip unused attachments.
- Form field text disappears after flattening—re-export via Print-to-PDF or ensure NeedAppearances is regenerated before flattening.
- Portal requires PDF/A compliance—supply an appropriate ICC color profile, OutputIntent, and PDF/A metadata alongside Ghostscript `-dPDFA=2 -dPDFACompatibilityPolicy=1`, then validate with veraPDF before submission.

## Sources (checked 2026-12-23)
- Ghostscript High-Level Output Devices (pdfwrite options): https://ghostscript.readthedocs.io/en/latest/VectorDevices.html#pdf-file-output
- Adobe Acrobat Help — Advanced PDF Size Reduction & Optimization: https://helpx.adobe.com/acrobat/desktop/create-documents/optimize-pdfs/advance-size-reduction.html
- QPDF Manual Command-Line Options: https://qpdf.readthedocs.io/en/stable/cli.html
