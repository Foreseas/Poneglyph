# OCR scanned documents: background

## Notes
OCRmyPDF uses Tesseract and preserves the visual appearance while adding a text layer; it can also optimise file size. Digital signatures are invalidated by adding a layer.

## Result format
A searchable PDF and optionally a text file, plus a quality note (languages, pages checked, problem pages).

## Failure cases
- Poor recognition: rescan at higher dpi, deskew, choose the correct language.
- Encrypted PDF: decrypt with permission first.
- Very large output: use `--optimize 2` or lower image resolution.

## Sources (checked 2026-12-18)
- OCRmyPDF documentation (ocrmypdf.readthedocs.io)
- Tesseract OCR documentation (tesseract-ocr.github.io)
