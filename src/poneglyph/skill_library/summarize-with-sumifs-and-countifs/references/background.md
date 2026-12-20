# Summarize with SUMIFS and COUNTIFS: background

## Notes
SUMIFS and COUNTIFS are robust and transparent for dashboards and reports. They recalculate automatically in all spreadsheet apps (whereas Excel and LibreOffice Calc pivot tables require manual refresh; Google Sheets pivots refresh automatically on source-range edits).

## Result format
A summary table (category | total | count | average) with the formulas documented, and a reconciliation against the overall total.

## Failure cases
- Result 0 unexpectedly: check spelling, trailing spaces, text vs number.
- #VALUE!: ranges differ in size.
- Wrong date range: check date system and cell types.

## Sources (checked 2026-12-18)
- Microsoft Support, SUMIFS, COUNTIFS, AVERAGEIFS function reference (support.microsoft.com)
- Google Docs Editors Help, SUMIFS (support.google.com/docs)
