# Convert tables from PDF to spreadsheets: background

## Notes
Lattice mode works when tables have visible gridlines; Stream mode uses whitespace alignment when borders are absent.

## Result format
Extracted spreadsheet, cleaning steps used, and reconciliation check (PDF total vs extracted total, row count).

## Failure cases
- Columns misaligned across pages: extract per page layout or use `pdfplumber` with explicit column x-coordinates.
- Encrypted PDF blocking extraction: request an original CSV/XLSX from the sender.

## Sources (checked 2026-12-20)
- Microsoft Support, import data from a PDF in Excel Power Query (support.microsoft.com)
- Tabula documentation (tabula.technology)
- Poppler `pdftotext` manual
