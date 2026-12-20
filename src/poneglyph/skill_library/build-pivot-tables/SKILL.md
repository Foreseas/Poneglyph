---
name: build-pivot-tables
description: "use this when you summarise a data table in Excel, LibreOffice Calc or Google Sheets with a pivot table: preparing clean tabular source data, choosing rows, columns, values and filters, grouping dates, percentage views, refreshing and avoiding common mistakes. Not for lookup formulas or charts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "office, pivot-table, excel, spreadsheet, summary, google-sheets"
  example-task: "Summarise a sales list by region and month with totals and share of total."
---
# Build pivot tables

## When to use / not
- Use to aggregate a list (sum, count, average) by categories.
- Not for lookups (see build-robust-lookup-formulas-in-excel) or charts (design-clear-charts).

## Prepare the source
1. One header row, unique header names, no blank or merged cells, one record per row.
2. Consistent types per column (real dates and numbers, not text).
3. Format the range as a table (Excel: Ctrl+T) so new rows are included on refresh.

## Build
1. Insert → PivotTable (Sheets: Insert → Pivot table), new sheet.
2. **Rows**: the category to list (e.g. Region). **Columns**: a second category with few values (e.g. Month). **Values**: the measure with the aggregation (Sum of Revenue). **Filters**: limit the whole pivot.
3. **Check the aggregation**: numbers stored as text become Count instead of Sum.
4. **Group dates** by month/quarter/year (right-click → Group).
5. **Show values as** % of grand total, % of row/column, or difference from previous.
6. **Sort** by value, not alphabetically, for rankings.
7. **Number format** set on the value field, not on cells.
8. Use slicers (Excel) or filters for interactive views.

## Refresh and pitfalls
- Refresh behaviour depends on the app: Excel and LibreOffice Calc do not update automatically when source data changes (Excel: Alt+F5 / Data → Refresh All; Calc: right-click → Refresh), whereas Google Sheets refreshes automatically when cells in the source range change (still verify the source range covers newly added rows).
- Calculated fields sum before dividing: averages of ratios can be wrong; compute ratios from sums.
- Blank rows or a second header in the data create "(blank)" items.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
