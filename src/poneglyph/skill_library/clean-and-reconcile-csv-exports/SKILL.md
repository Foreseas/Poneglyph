---
name: clean-and-reconcile-csv-exports
description: "use this when cleaning messy bank, CRM, e-commerce or ERP CSV exports before importing them into accounting, BI or spreadsheet tools: fixing UTF-8/Windows-1252 encoding and delimiter mismatches, normalizing dates and European vs US decimal separators, deduplicating rows and reconciling record counts and numeric totals. Not for exporting CSVs safely from web apps."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "data, csv, cleaning, reconciliation, spreadsheets, etl"
  example-task: "Clean three monthly European bank CSV exports (semicolon-delimited, comma decimals, Latin-1 encoding) and reconcile totals before accounting import."
---
# Clean and reconcile CSV exports

## When to use / not
- Use for cleaning, normalizing and verifying inbound CSV data exports prior to analysis or import.
- Not for preventing CSV formula injection on outbound web-app exports (see export-csv-safely).

## Steps
1. **Preserve the raw file untouched** and record baseline control totals first (row count, sum of amount columns, min/max dates).
2. **Fix encoding and delimiters explicitly**: detect UTF-8 (with or without BOM) vs Windows-1252/ISO-8859-1 (corrupted umlauts like `Ã¼` signal UTF-8 read as Latin-1); confirm comma vs semicolon vs tab delimiter and quoting rules per RFC 4180.
3. **Prevent spreadsheet auto-corruption**: never double-click a CSV directly into Excel when it contains leading-zero IDs (ZIP codes, phone numbers, IBANs, SKUs) or ambiguous dates — use Data > From Text/CSV with explicit column types.
4. **Normalize dates and numbers**: convert all dates to ISO 8601 (`YYYY-MM-DD`); standardize decimal/thousands separators (e.g. `1.234,56` -> `1234.56`), strip currency symbols and convert accounting parentheses `(120.00)` to `-120.00`.
5. **Trim whitespace and standardize nulls carefully**: strip accidental leading/trailing spaces and non-breaking spaces (` `), preserve legitimate embedded newlines inside RFC 4180 quoted fields unless the target schema requires flattening, keep literal text like `"NA"` or `"null"` unless the schema explicitly maps them to NULL, and treat incoming formula-like cells (`=`, `+`, `-`, `@`) as plain data.
6. **Deduplicate deterministically**: define the natural key (e.g. `transaction_id`, or `date + amount + counterparty + reference`), inspect duplicates before dropping, and log every removed row.
7. **Reconcile after cleaning**: compare final row count, date range and column sums against the raw baseline; every single cent or row difference must be explained by logged drops or fixes.

## Pitfalls
- Opening a CSV in Excel, saving it back, and silently turning `00412` into `412` or `03/04/2026` into the wrong month.
- Stripping thousands separators and decimals in the wrong order, multiplying amounts by 100.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
