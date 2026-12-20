---
name: convert-tables-between-pdf-and-spreadsheets
description: "use this when you need to extract structured tables from digital PDFs such as bank statements, price lists or public reports into Excel, LibreOffice Calc or CSV: checking whether the PDF has a text layer, choosing extraction tools like Power Query, Tabula or pdftotext, fixing wrapped rows and merged columns, and reconciling totals. Not for OCR of scanned images."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "office, pdf-tables, data-extraction, spreadsheet, power-query, tabula"
  example-task: "Extract a 12-page supplier price list from a digital PDF into Excel and verify all row counts."
---
# Convert tables from PDF to spreadsheets

## When to use / not
- Use for digital PDFs with selectable text.
- Not for scanned image PDFs (run OCR first; see ocr-scanned-documents).

## Steps
1. **Verify text layer**: try selecting a cell in the PDF viewer. If text is selectable, proceed; otherwise run OCR first.
2. **Choose the right extractor**:
   - **Excel Power Query** (Data > Get Data > From File > From PDF): best built-in option; lets you preview detected tables and combine pages reproducibly.
   - **Tabula** (open-source desktop tool): draw exact table boundaries per page and choose Lattice (ruled lines) vs Stream (whitespace) mode.
   - **CLI** (`pdftotext -layout file.pdf -` or Python `pdfplumber`): best for repeatable batch extraction.
3. **Inspect common breakage**: wrapped multi-line descriptions split into extra rows, repeating page headers mixed into data rows, shifted columns when a cell is blank, currency symbols or thousand separators.
4. **Clean reproducibly** (see clean-spreadsheet-data): remove repeated headers, merge wrapped lines, convert text numbers/dates with explicit locale.
5. **Reconcile against the PDF**: compare row count, sum of numeric columns, and spot-check first, middle and last rows on each page.

## Pitfalls
- Copy-pasting directly from a PDF viewer merges columns unpredictably.
- Silent locale errors: `1.234` read as 1.234 instead of 1,234.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
