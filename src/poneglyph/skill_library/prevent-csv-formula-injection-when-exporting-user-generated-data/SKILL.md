---
name: prevent-csv-formula-injection-when-exporting-user-generated-data
description: "use this when a web app or reporting tool exports user-supplied strings (names, comments, support tickets, addresses) to `.csv` or `.xlsx` files that staff open in Excel or LibreOffice Calc, and you need to neutralize formula/DDE injection (`=`, `+`, `-`, `@`, TAB, CR) cleanly without mangling numeric columns. Not for internal machine-only CSV pipelines."
metadata:
  version: "1.0.1"
  status: "unverified"
  not-checked: "examples were not executed; not verified against the cited sources"
  resources: "references/background.md"
  tags: "security, csv, spreadsheets, injection, export, backend"
  example-task: "Harden an admin 'Export Users to CSV' endpoint so a user whose display name is `=HYPERLINK(...)` cannot execute formulas or exfiltrate data when opened in Excel."
---
# Prevent CSV formula injection when exporting user-generated data

## When to use / not
- Use on every user-facing or admin CSV/spreadsheet export containing untrusted or user-editable text fields.
- Not for machine-to-machine data feeds consumed strictly by parsers (prefixing quotes alters raw data; sanitize only on spreadsheet-bound exports or use `.xlsx` explicit string cell types).

## Steps
1. **Prefer native `.xlsx` with explicit string cell types for text and phone/ID columns:** libraries like `openpyxl` or `exceljs` can write free-text strings, phone numbers, and IDs as explicit string cells (not formula cells), preventing spreadsheet auto-evaluation. The default is not safe everywhere: openpyxl (`ws["A1"] = "=..."`) and XlsxWriter (`write()`) turn a string starting with `=` into a formula; set `cell.data_type = "s"`, or use `write_string()` or the option `strings_to_formulas: False`.
2. **Sanitize untrusted text cells in CSV exports before quoting:** check if any string field (after optional leading whitespace/tabs/newlines) starts with a formula trigger character: `=`, `+`, `-`, `@`, `\t` (0x09), `\r` (0x0D), `\n` (0x0A) or a full-width form (`＝ ＋ － ＠`). Skip all leading whitespace for this check, no-break spaces too: `   =SUM(...)` got past json-2-csv (CVE-2026-9673).
3. **Prefix dangerous text cells cleanly with a single quote (`'`):** e.g., turn `=1+1` into `'=1+1` (inside standard RFC 4180 double-quote CSV escaping) so Excel/Calc treats the cell as literal text rather than an executable formula.
4. **Separate validated numeric columns from string/phone columns and test reopening:** keep strictly validated `int`/`float` columns (like `-42.50`) as genuine numbers, treat phone numbers (`+15551234567`) and IDs as explicit string cells (or escaped text in CSV), and **test reopening the exported CSV in Excel and Calc** to verify genuine negative numbers work while formula payloads remain inert.
5. **Use standard CSV writers and set safe download headers:** always serialize with a real CSV library (never manual string concatenation with `,`), strip/normalize embedded CRLF if inappropriate, and serve downloads with `Content-Type: text/csv; charset=utf-8` and `Content-Disposition: attachment; filename="export.csv"`.

## Pitfalls
- Only checking `cell.startswith('=')` — misses `+`, `-`, `@`, and leading tab/CR characters that Excel and Calc also evaluate as formulas.
- Escaping strings BEFORE validating numbers, accidentally turning legitimate negative balances (`-12.50`) into non-summable strings (`'-12.50`) in accounting reports.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
