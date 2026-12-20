# Compare two spreadsheet versions: background

## Notes
Key-based reconciliation catches structural shifts that visual side-by-side scanning misses.

## Result format
Diff summary (added count, removed count, changed count, total variance) plus a filtered table of changes.

## Failure cases
- Duplicate keys exist: aggregate by key first or add another column to make the key unique.
- Text case differences: `XMATCH`/`XLOOKUP` are case-insensitive; use `EXACT` if case matters.

## Sources (checked 2026-12-20)
- Microsoft Support, XLOOKUP, XMATCH and Spreadsheet Compare (support.microsoft.com)
- Microsoft Learn, Power Query merge queries (learn.microsoft.com/power-query)
