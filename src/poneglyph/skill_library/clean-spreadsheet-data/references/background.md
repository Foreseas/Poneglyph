# Clean spreadsheet data: background

## Notes
Power Query records each transformation and can refresh on new data, which makes cleaning reproducible. Excel stores numbers with 15 significant digits of precision.

## Result format
The cleaned table plus a cleaning log (step | column | rule | rows affected) and a list of records flagged for manual review.

## Failure cases
- Ambiguous dates (03/04): ask for the source format or check other rows.
- Duplicates with conflicting data: keep both, flag for a person to decide.
- Very large files: use Power Query or a database instead of formulas.

## Sources (checked 2026-12-17)
- Microsoft Support, top ten ways to clean your data (support.microsoft.com)
- Microsoft Learn, Power Query documentation (learn.microsoft.com/power-query)
- Microsoft Support, Excel specifications and limits (precision 15 digits)
