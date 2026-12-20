# Build pivot tables: background

## Notes
Pivot tables are the fastest safe way to summarise without formulas. In Excel, GETPIVOTDATA references pivot values robustly; Power Pivot or the data model handles multiple related tables.

## Result format
The pivot layout (rows, columns, values with aggregation, filters), any grouping and 'show values as' settings, and a note on how to refresh.

## Failure cases
- Count instead of Sum: convert text numbers (Data → Text to Columns or VALUE).
- Dates not grouping: some cells are text dates; fix the column type.
- Source range not extending: convert source to a table and change the data source.

## Sources (checked 2026-12-17)
- Microsoft Support, create a PivotTable to analyze worksheet data (support.microsoft.com)
- Google Docs Editors Help, create and use pivot tables (support.google.com/docs)
- LibreOffice Help, Pivot Table (help.libreoffice.org)
