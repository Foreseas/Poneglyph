# Prevent CSV formula injection when exporting user-generated data: background

## Notes
CSV formula injection (CWE-1236) lets attackers run hyperlinks, data-exfiltration formulas, or legacy DDE payloads right inside an admin's spreadsheet.

## Result format
A hardened CSV/XLSX export helper with unit tests and spreadsheet reopen checks covering `=`, `+`, `-`, `@`, TAB, CR, phone/ID strings, and valid negative numbers.

## Failure cases
- Users complain the leading `'` character shows up in a downstream script parsing the CSV: offer two separate formats — a raw JSON/machine API for scripts and a sanitized CSV/XLSX for spreadsheet users.
- Attacker embeds a newline inside a multi-line address followed by `=1+1`: ensure your CSV serializer properly wraps multi-line cells in RFC 4180 double quotes and escapes internal quotes as `""`.

## Sources (checked 2026-12-23)
- OWASP: CSV Injection Attack & Prevention (https://community.owasp.org/attacks/CSV_Injection)
- MITRE CWE-1236: Improper Neutralization of Formula Elements in a CSV File (https://cwe.mitre.org/data/definitions/1236.html)
