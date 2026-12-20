---
name: summarize-with-sumifs-and-countifs
description: "use this when you need totals, counts or averages in a spreadsheet by one or more conditions, such as sales per region and month, using SUMIFS, COUNTIFS, AVERAGEIFS, SUMIF and COUNTIF in Excel, LibreOffice Calc or Google Sheets, including date ranges, wildcards and comparisons with pivot tables. Not for lookups."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "office, sumifs, countifs, spreadsheet, excel, conditional-sums"
  example-task: "Compute revenue per region for Q1 2026 and count orders above 100 euros."
---
# Summarize with SUMIFS and COUNTIFS

## Functions
- `=SUMIFS(sum_range; criteria_range1; criteria1; [criteria_range2; criteria2]…)`
- `=COUNTIFS(criteria_range1; criteria1; …)`
- `=AVERAGEIFS(average_range; criteria_range1; criteria1; …)`
- Older `SUMIF`/`COUNTIF` take only one condition (`SUMIF` puts `sum_range` last, whereas `SUMIFS` puts `sum_range` first; both `COUNTIF` and `COUNTIFS` start with `criteria_range, criteria`).

## Criteria
- Exact: `"North"` or a cell reference `A2`
- Comparisons: `">100"`, `"<>Done"`, `">="&E2`
- Wildcards: `"M*"`, `"???-12"`; literal `*` with `~`
- Dates: `">="&DATE(2026;1;1)` and `"<"&DATE(2026;4;1)` for Q1

## Steps
1. Check the data: one record per row, numbers stored as numbers, dates as dates (see clean-spreadsheet-data).
2. Put categories in a list (regions) and write the formula next to the first, fill down.
3. Lock ranges with `$`: `=SUMIFS($D$2:$D$999;$B$2:$B$999;$A2)`.
4. Verify with a grand total: sum of groups = total (or explain differences like blanks).
5. Use a pivot table instead when you need many groupings or drill-down (see build-pivot-tables).

## Pitfalls
- Sum range and criteria ranges of different sizes cause errors.
- Numbers stored as text are not summed.
- Locale: argument separator is `;` in German locales, `,` in English.
- AVERAGEIFS returns `#DIV/0!` when no rows match; wrap with `IFERROR`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
