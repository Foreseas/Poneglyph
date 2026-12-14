# Background: Word to PDF

## Notes
Fonts carry an embedding permission (the OpenType fsType flags): installable, editable, preview-and-print, or restricted. Restricted fonts must not be embedded; Word then substitutes a font or, with "Bitmap text when fonts may not be embedded", draws the text as images. Embedding fonts in a DOCX lets another Word open it with the same fonts; preview-and-print fonts make the document read-only on that machine.

PDF/A (ISO 19005) requires all fonts to be embedded, which is why the PDF/A tick box is a quick way to force embedding. It also forbids some features (for example encryption), so do not use it for password-protected PDFs.

Metric-compatible fonts (Carlito, Caladea, Liberation) have the same character widths as the Microsoft fonts they replace, so line and page breaks stay the same even though the glyphs look slightly different.

## Result format
Diagnosis (which cause from the table), exact export steps for the user's app, and the verification results (pdffonts table, page count).

## Failure cases
- The licence forbids embedding and the font is required by brand rules: ask the font owner for an embeddable licence, or convert text to outlines in a layout app (text is then not searchable).
- The DOCX uses text boxes and floating images that never match in LibreOffice: convert with desktop Word or Word via automation on Windows.
- Tracked changes must stay visible for a legal review: export with markup on purpose and state that in the file name.

## Sources (checked 2026-12-14)
- Microsoft Support: Save or convert to PDF; Benefits of embedding custom fonts; Word layout and compatibility options.
- ISO 19005 (PDF/A) overview by the PDF Association.
- LibreOffice Help: command line parameters (--convert-to), font replacement table.
- Poppler pdffonts and fontconfig fc-match manuals.
