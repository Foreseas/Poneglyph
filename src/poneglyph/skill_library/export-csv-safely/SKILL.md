---
name: export-csv-safely
description: "Use this when generating CSV or spreadsheet exports from user-controlled data, especially files opened in Excel, LibreOffice or Google Sheets. Covers CSV formula injection and the OWASP prefix rule, RFC 4180 quoting and line endings, Python newline handling, UTF-8 BOM and semicolon delimiters for European Excel, numbers and IDs Excel corrupts (leading zeros, more than 15 digits, dates), when to ship XLSX instead, and streaming, authorization and test cases."
metadata:
  version: "0.1.0"
  tags: "csv, csv-export, csv-injection, formula-injection, excel, spreadsheet, rfc-4180, utf-8-bom, delimiter, semicolon, leading-zeros, xlsx, data-export, python-csv, newline"
  requires: "code-reading"
  example-task: "Our admin panel exports support tickets with subject, body, customer name, phone and order number as CSV for German finance staff using Excel; write the export and list what can go wrong."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 14/20 without"
  sources: "OWASP CSV Injection page, RFC 4180, Python csv module docs (newline=''), Microsoft Excel documentation on number precision and text import"
  not-checked: "Google Sheets IMPORT* function behaviour changes; Numbers on macOS"
---

# Export CSV safely

Inputs: columns and which are user-controlled, who opens the file and with
what (Excel locale, a parser, another system), row counts, and access rules.
Output: an export that cannot run formulas, opens correctly in the target tool,
and has tests.

## Decision table

| Consumer | Format |
| --- | --- |
| Humans in Excel, values must stay exact (IDs, phone numbers, codes) | XLSX with text-typed cells (openpyxl, Apache POI), not CSV; openpyxl turns a string starting with `=` into a formula cell, so set `cell.data_type = "s"` and re-open the file to check for formulas |
| Humans in Excel, CSV required | UTF-8 with BOM, locale delimiter (semicolon for German Excel), formula neutralization |
| Machine import | RFC 4180, UTF-8 without BOM, comma, no formula prefixing unless the consumer agrees |

## Formula injection

- Cells starting with `=`, `+`, `-`, `@`, tab (0x09), carriage return (0x0D), line feed (0x0A) or full-width variants (`＝ ＋ － ＠`) can be evaluated as formulas (DDE, HYPERLINK exfiltration). OWASP: prefix such cells with a single quote `'` and quote the field so separators cannot break out; the OWASP page warns that Excel may drop the quote on save and reopen, so open the export in the target applications to test it, or use typed XLSX cells.
- Apply it to user-controlled text; leave a value unprefixed only if it parsed as a number (a legitimate negative amount), per value, not because the column is declared numeric.
- Neutralize after any trimming or normalization, and check every cell, not just the first column.

## Writing correctly

```python
import csv, io
def safe(v: str) -> str:
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r", "\n", "＝", "＋", "－", "＠") else v
with open(path, "w", encoding="utf-8-sig", newline="") as f:   # BOM for Excel; newline="" is required
    w = csv.writer(f, delimiter=";", quoting=csv.QUOTE_ALL)
    w.writerow(["subject", "body", "phone"])
    for t in tickets:
        w.writerow([safe(t.subject), safe(t.body), safe(t.phone)])
```

- Use a CSV library: fields with the delimiter, quotes, CR or LF must be quoted and inner quotes doubled.
- Python: open with `newline=""`, otherwise rows gain blank lines on Windows.
- UTF-8 without a BOM opens as a legacy code page in many Excel versions (umlauts break); `utf-8-sig` writes the BOM. Do not add a `sep=;` first line: other parsers read it as data.

## Values Excel changes on open

- Leading zeros dropped (postcodes, order numbers), numbers over 15 significant digits rounded (card-like IDs, long order IDs), strings like `1-2` or `MARCH1` turned into dates, `1E5` into a number. CSV cannot force text; use XLSX text cells or tell users to import with text columns.

## Operations

- Export uses the same object-level authorization as the screen; filter in the query, not after.
- Stream rows for large exports or run a background job and hand out a short-lived download link. Excel holds at most 1,048,576 rows and 32,767 characters per cell: split or reject beyond that.

## Tests

- Cells `=1+1`, `@SUM(A1)`, `-2+3`, `+cmd`, tab-prefixed and CR-prefixed values arrive as text.
- Values with `;`, `,`, `"` and newlines round-trip through `csv.reader` with the same delimiter.
- Umlauts and emoji display in Excel; an ID with a leading zero and a 16-digit ID stay intact (XLSX path).
