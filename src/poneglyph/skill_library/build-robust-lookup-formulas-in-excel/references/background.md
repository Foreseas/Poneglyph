# Background: lookup formulas

## Notes
- Microsoft Support, VLOOKUP function: range_lookup is optional; TRUE or omitted means approximate match and requires the first column sorted ascending; FALSE means exact.
- Microsoft Support, XLOOKUP function: match_mode 0 exact (default), -1 exact or next smaller, 1 exact or next larger, 2 wildcard; search_mode 1 first-to-last, -1 last-to-first, 2/-2 binary search requiring sorted data; available in Microsoft 365, Excel 2021, Excel 2024, Excel for the web and mobile.
- Microsoft Support, "How to correct a #N/A error in the VLOOKUP function": numbers formatted as text, leading or trailing spaces, approximate match on unsorted data.
- Microsoft Support, #SPILL! error: spill range not blank, table cannot contain spilled arrays.
- Google Sheets supports XLOOKUP (since 2022), FILTER and INDEX/MATCH; VLOOKUP is_sorted defaults to TRUE there as well.
- CHAR(160) is the non-breaking space in Windows code pages; TRIM removes only CHAR(32) spaces.

## Result format
Fixed formula in a code line, a three-line explanation, then cleaning and check formulas.

## Failure cases
- File must open in Excel 2016/2019: avoid XLOOKUP, FILTER, LET and dynamic arrays.
- Keys differ only by formatting (e.g. "DE-001" vs "DE001"): build a normalised key column in both tables.
- Lookups across closed workbooks: links break when files move; consider Power Query merge instead.

## Sources (checked 2026-12-17)
- Microsoft Support: VLOOKUP, XLOOKUP, XMATCH, FILTER, INDEX, MATCH, IFNA function pages; #N/A and #SPILL! troubleshooting articles.
- Google Docs Editors Help: XLOOKUP, VLOOKUP.
