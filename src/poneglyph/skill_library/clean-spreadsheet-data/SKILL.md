---
name: clean-spreadsheet-data
description: "use this when a spreadsheet or exported list is messy and must be normalised before analysis: trimming spaces, fixing text numbers and dates, splitting and merging columns, standardising categories, finding duplicates and blanks, all reproducibly with formulas or Power Query. Not for reading files programmatically."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "data, data-cleaning, spreadsheet, excel, duplicates, power-query"
  example-task: "Normalise a customer list export with mixed date formats, duplicate rows and inconsistent country names."
---
# Clean spreadsheet data

## When to use / not
- Use in Excel, Calc or Sheets on human-edited or exported lists.
- Not for code that parses files (see read-spreadsheet-files-safely, export-csv-safely).

## Steps
1. **Copy first**: keep the raw data sheet untouched; clean in a new sheet or with Power Query (Excel: Data → Get & Transform).
2. **Profile**: per column count blanks, distinct values, types; sort to see odd values.
3. **Whitespace and invisible characters**: `TRIM`, `CLEAN`; non-breaking spaces need `SUBSTITUTE(A2;CHAR(160);" ")`.
4. **Text numbers**: `VALUE` or multiply by 1; watch decimal comma vs point.
5. **Dates**: convert text dates with `DATE` from parts or Text to Columns with explicit order (DMY vs MDY); check a few manually.
6. **Split / combine**: Text to Columns, `TEXTSPLIT` (newer Excel), `TEXTJOIN`, Flash Fill for patterns.
7. **Standardise categories**: mapping table (raw → standard) + lookup; consistent case with `PROPER`/`UPPER`.
8. **Duplicates**: decide the key (e.g. email); mark with `COUNTIFS` before removing; Remove Duplicates only after review.
9. **Blanks and outliers**: decide per column: fill, flag or leave; never invent values.
10. **Document** each step (or keep Power Query steps) so it can be repeated on the next export.

## Pitfalls
- Leading zeros (postcodes, IDs) lost when converted to numbers: keep as text.
- Long numbers above 15 digits are rounded by Excel: import as text.
- Auto-conversion of codes into dates (e.g. gene names, "1-2"): import with column types set.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
