---
name: clean-imported-csv-dates-and-leading-zeros-in-spreadsheets
description: "use this when opening a CSV in Excel, LibreOffice Calc, or Google Sheets corrupts postal codes, phone numbers, SKUs (dropping leading zeros), turns IDs into scientific notation, or misparses DD/MM/YYYY vs MM/DD/YYYY dates. Not for automated ETL pipelines."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, spreadsheets, csv, data-cleaning, dates, formatting"
  example-task: "Import a bank-and-customer CSV containing 5-digit German postal codes (01067) and DD.MM.YYYY dates into Excel without losing leading zeros or scrambling dates."
---
# Clean imported CSV dates and leading zeros in spreadsheets

## When to use / not
- Use whenever importing external CSV/TSV exports (bank statements, CRM exports, supplier catalogs) containing IDs, ZIP codes, or regional date/decimal formats.
- Not for programmatic multi-gigabyte data ingestion (use Python/DuckDB/SQL instead).

## Steps
1. **Never double-click the CSV file directly:** open a blank workbook first and use *Data -> From Text/CSV* (Excel Power Query), *File -> Import* (Google Sheets, uncheck 'Convert text to numbers, dates, and formulas'), or the Calc Text Import dialog.
2. **Match the file's actual character encoding and delimiter:** select the file's real encoding (often `65001: UTF-8`, or `Windows-1252`/Latin-1 for legacy exports) so umlauts/accents do not turn into mojibake, and confirm comma vs. semicolon delimiter.
3. **Force `Text` type on identifier columns before type inference:** in Excel Power Query, **remove the automatic `Changed Type` step first**, set postal codes, phone numbers, IBANs, EAN/UPC barcodes, and account IDs to `Text`, and verify with test values like `01067` (leading zero) and a **17-digit identifier** (which truncates past 15 digits in IEEE-754 float).
4. **Parse regional dates and decimals using the source locale:** after fixing text IDs in Power Query, apply **Using Locale** (e.g., `de-DE` for `DD.MM.YYYY` and `1.234,56`) rather than relying on your OS locale, or build dates explicitly with `DATE(year, month, day)`.
5. **Save a working copy in native format (`.xlsx` / `.ods`):** CSV strips formatting on save; keep the raw CSV untouched as an immutable source.

## Pitfalls
- Saving over the original `.csv` after Excel already stripped leading zeros — the dropped digits and truncated 16-digit IDs are permanently destroyed.
- Sorting mixed text-and-date columns where half the rows parsed as US `MM/DD` and the rest stayed text.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
