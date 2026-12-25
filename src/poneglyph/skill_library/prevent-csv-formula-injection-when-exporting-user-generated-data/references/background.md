# Prevent CSV formula injection when exporting user-generated data: background

## Notes
CSV formula injection (CWE-1236) lets attackers run hyperlinks, data-exfiltration formulas, or legacy DDE payloads right inside an admin's spreadsheet.

## Result format
A hardened CSV/XLSX export helper with unit tests and spreadsheet reopen checks covering `=`, `+`, `-`, `@`, TAB, CR, phone/ID strings, and valid negative numbers.

## Failure cases
- Users complain the leading `'` character shows up in a downstream script parsing the CSV: offer two separate formats — a raw JSON/machine API for scripts and a sanitized CSV/XLSX for spreadsheet users.
- A server converts the CSV with headless LibreOffice and the formulas come back: without token 13 in the import filter LibreOffice evaluates cells starting with `=`; pass it as `false` (`--infilter="CSV:44,34,76,1,,0,false,false,false,false,false,0,false"`).
- Attacker embeds a newline inside a multi-line address followed by `=1+1`: ensure your CSV serializer properly wraps multi-line cells in RFC 4180 double quotes and escapes internal quotes as `""`.

## Sources
- OWASP: CSV Injection Attack & Prevention (https://community.owasp.org/attacks/CSV_Injection)
- MITRE CWE-1236: Improper Neutralization of Formula Elements in a CSV File (https://cwe.mitre.org/data/definitions/1236.html)
- json-2-csv: CVE-2026-9673, filter bypassed with leading spaces (https://github.com/advisories/GHSA-g27c-q7cp-mhx6)
- XlsxWriter: `strings_to_formulas` (https://xlsxwriter.readthedocs.io/workbook.html)
- LibreOffice: CSV filter parameters, token 13 (https://help.libreoffice.org/latest/en-US/text/shared/guide/csv_params.html)
