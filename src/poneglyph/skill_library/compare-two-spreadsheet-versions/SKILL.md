---
name: compare-two-spreadsheet-versions
description: "use this when you have two versions of a spreadsheet list, inventory, price sheet or budget and need to find every added, removed or changed row and cell: establishing a unique row key, using lookup formulas or Power Query joins, highlighting value deltas, and producing a reconciliation summary. Not for tracking changes in word-processor documents."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "office, spreadsheet-diff, reconciliation, excel, comparison, auditing"
  example-task: "Compare last month's and this month's 800-row supplier price list to find price increases, new items and discontinued items."
---
# Compare two spreadsheet versions

## Steps
1. **Back up both files** and verify they share the same structure (column names, units, currency).
2. **Identify a unique key** per row (SKU, ID, email). If no single column is unique, prefer a multi-column join in Power Query (Merge Queries on multiple key columns) to avoid delimiter collisions; if using a helper formula key (`=A2&"|"&B2`), verify the delimiter never appears in the data and check uniqueness with `COUNTIF`.
3. **Find added and removed rows**:
   - On New sheet: `=IF(ISNA(XMATCH(Key, OldKeyRange)), "Added", "Present")`
   - On Old sheet: `=IF(ISNA(XMATCH(Key, NewKeyRange)), "Removed", "Present")`
4. **Find changed values** on matched rows: look up the old value beside the new value (`XLOOKUP`) and compute `Delta = New - Old` and `% Change = IF(Old=0, IF(New=0, 0, "n/a (from 0)"), (New-Old)/ABS(Old))` (or `=New<>Old` for text).
5. **Filter or conditionally format** non-zero deltas; sort by absolute impact so the biggest changes sit on top.
6. **Reconcile totals**: `Old Total + Added - Removed + Net Changes on Matched = New Total`. Any unexplained difference means duplicate keys or missed rows.
7. **For whole-workbook structural diffs**, use Excel's built-in Spreadsheet Compare (where available) or Power Query Full Outer Join on the key.

## Pitfalls
- Comparing row-by-row by row number (`=Sheet1!B2=Sheet2!B2`) breaks as soon as one row is inserted or sorted differently.
- Trailing spaces or number-vs-text keys causing false "Added/Removed" pairs.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
