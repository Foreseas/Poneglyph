---
name: build-robust-lookup-formulas-in-excel
description: "use this when someone builds, fixes or reviews lookup formulas in Excel or Google Sheets that pull values from another table (VLOOKUP, HLOOKUP, INDEX/MATCH, XLOOKUP, XMATCH, FILTER) and gets wrong values, #N/A, #SPILL! or results that break when columns move: exact versus approximate match defaults, keys stored as text versus numbers, invisible spaces, duplicate keys, two-key lookups, error handling that hides real problems, version availability and performance. Not for opening or importing CSV files and not for spreadsheet export from code (export-csv-safely)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "office, excel, spreadsheet, xlookup, vlookup, index-match, google-sheets, formeln, sverweis"
  example-task: "Our price list lookup with VLOOKUP returns wrong prices for some article numbers and #N/A for others, and broke last week when someone inserted a column. Fix it."
---

# Build robust lookup formulas in Excel

## When to use / not

Use for formulas that fetch values from a lookup table. Not for CSV import problems or pivot tables.

## Choose the function

| Need | Use | Watch |
| --- | --- | --- |
| Excel 365, 2021, 2024, web, or Google Sheets | **XLOOKUP**(key, key_col, return_col, "not found", 0) | exact match is the default; not available in Excel 2019 or older (#NAME? there) |
| Older Excel | **INDEX(return_col, MATCH(key, key_col, 0))** | the 0 in MATCH means exact |
| VLOOKUP kept for compatibility | VLOOKUP(key, table, col, **FALSE**) | the 4th argument defaults to TRUE (approximate): unsorted tables then return **wrong values silently**; column number breaks when columns are inserted |
| Several results | FILTER(table, key_col = key, "none") | spills; needs empty cells below (#SPILL! otherwise) |
| Two keys | XLOOKUP(1, (col1 = k1) * (col2 = k2), return_col) or a helper key column k1&"|"&k2 | a separator prevents "12"&"3" = "1"&"23" |
| Ranges such as tax brackets or discounts | approximate match on purpose: XLOOKUP(..., -1) or MATCH(..., 1) on an ascending sorted column | document that it is intentional |

## Why lookups fail

1. **Number vs text**: 1001 and "1001" do not match. Check with ISTEXT/ISNUMBER; convert with VALUE or --, or TEXT for leading-zero codes. Green triangles show numbers stored as text.
2. **Invisible characters**: trailing spaces, non-breaking spaces (CHAR(160)) from web or PDF copies, line breaks. Clean with TRIM(SUBSTITUTE(x, CHAR(160), " ")) and CLEAN, ideally in the source data.
3. **Duplicates**: all functions return the first match (XLOOKUP can search last-to-first with search_mode -1). Check with COUNTIF(key_col, key) > 1.
4. **Wildcards**: * and ? in keys act as wildcards in VLOOKUP/MATCH; XLOOKUP only with match_mode 2. Escape with ~.
5. **Relative references**: lock the lookup range with $ or use structured table references (Table1[ArticleNo]) so copying down does not shift it.
6. Case: lookups are case-insensitive; for case-sensitive keys use XLOOKUP(TRUE, EXACT(key_col, key), return_col).

## Error handling

Do not wrap everything in IFERROR(..., ""): it hides typos, broken ranges and missing data. Use XLOOKUP's if_not_found argument or IFNA (only #N/A) and show a visible "not found" value; count misses.

## Performance

Prefer table columns over whole columns in old Excel; for very large sorted data XLOOKUP binary search (search_mode 2) is fast but returns wrong results on unsorted data. Avoid volatile OFFSET/INDIRECT in lookup chains.

## Output

The corrected formula, why the old one failed, a data cleaning step, and a check formula (count of not-found and duplicate keys).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
