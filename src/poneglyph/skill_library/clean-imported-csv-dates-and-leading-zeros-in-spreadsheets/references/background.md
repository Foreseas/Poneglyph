# Clean imported CSV dates and leading zeros in spreadsheets: background

## Notes
Once a spreadsheet converts a 16+ digit numeric string to floating-point or drops leading zeros and saves back to CSV, the original characters cannot be recovered.

## Result format
A clean native workbook with intact UTF-8 text, preserved leading zeros, and unambiguous ISO (`YYYY-MM-DD`) dates.

## Failure cases
- Dates imported as text still will not sort chronologically: use `Data -> Text to Columns` (Step 3: Date DMY/MDY) or Power Query 'Using Locale'.
- Numbers with European comma decimals (`1.234,56`) import as text: delete Power Query's auto `Changed Type` step, keep identifier columns as `Text`, then apply **Using Locale** (e.g., German) to decimal and date columns.

## Sources (checked 2026-12-23)
- Microsoft Support: Import or export text (.txt or .csv) files (https://support.microsoft.com/en-us/office/import-or-export-text-txt-or-csv-files-5250ac4c-663c-47ce-937b-339e391393ba)
- RFC 4180: Common Format and MIME Type for CSV Files (https://datatracker.ietf.org/doc/html/rfc4180)
