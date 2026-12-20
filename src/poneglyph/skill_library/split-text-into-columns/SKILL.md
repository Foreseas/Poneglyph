---
name: split-text-into-columns
description: "use this when a spreadsheet column contains combined text such as full names, addresses, codes or CSV lines that must be split into separate columns, using Text to Columns, TEXTSPLIT, formulas like LEFT, RIGHT, MID, FIND and TEXTBEFORE/TEXTAFTER, and keeping leading zeros and dates intact. Not for cleaning duplicates."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "office, text-to-columns, textsplit, spreadsheet, excel, parsing"
  example-task: "Split a column of 'Last name, First name' entries into two columns."
---
# Split text into columns

## Options
1. **Text to Columns** (Excel: Data > Text to Columns; Sheets: Data > Split text to columns):
   - Delimited: comma, semicolon, tab, space or custom; **leave "Treat consecutive delimiters as one" OFF by default** so empty fields stay aligned (turn it on only for irregular whitespace), and test consecutive and quoted delimiters.
   - Fixed width: click to set breaks.
   - Set each column's format before finishing: **Text** for IDs, postcodes and long numbers.
   - It overwrites columns to the right — insert empty columns first.
2. **Formulas** (dynamic, update when source changes):
   - `=TEXTSPLIT(A2;", ")` (newer Excel, Sheets has `SPLIT`)
   - `=TEXTBEFORE(A2;", ")`, `=TEXTAFTER(A2;", ")`
   - Classic: first name after comma: `=TRIM(MID(A2;FIND(",";A2)+1;LEN(A2)))` (using `LEN(A2)` avoids truncating long strings); last name: `=TRIM(LEFT(A2;FIND(",";A2)-1))`.
3. **Flash Fill** (Ctrl+E) for patterns by example; results are static.

## Steps
1. Copy the sheet first.
2. Inspect separators and exceptions (missing separators, extra spaces, quotes).
3. Choose method; prefer formulas if the data is refreshed regularly.
4. Check a sample, especially rows with exceptions; `IFERROR` for missing separators.
5. Trim spaces after splitting.

## Pitfalls
- Leading zeros lost when a column is converted to numbers.
- Decimal commas vs points in CSV from other locales.
- Dates auto-converted in unexpected formats.
- Text longer than 15 digits (e.g. card or account numbers) rounded by Excel.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
