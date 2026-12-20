---
name: audit-spreadsheet-formulas-for-errors
description: "use this when reviewing an important spreadsheet model, budget or report before sharing or making decisions from it: finding formula errors (#REF!, #NAME?, #VALUE!, #N/A, #DIV/0!), spotting hardcoded numbers inside formulas, checking range completeness, circular references, hidden rows and reconciling totals. Not for cleaning raw data."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "office, spreadsheet-audit, formulas, excel, quality-check, error-checking"
  example-task: "Audit a quarterly budget workbook before sending it to management."
---
# Audit spreadsheet formulas for errors

## Steps
1. **Show all formulas** (Excel/Calc: ``Ctrl+` ``, Sheets: View > Show > Formulas) to scan for inconsistencies in rows/columns.
2. **Search for error values**: `#REF!`, `#NAME?`, `#VALUE!`, `#N/A`, `#DIV/0!`, `#NUM!`, `#SPILL!`; fix the root cause rather than hiding everything inside `IFERROR`.
3. **Check formula consistency**: every row in a calculated column should share the same formula pattern; flag manual overrides or hardcoded numbers inside formulas.
4. **Verify SUM ranges**: confirm totals include the first and last rows and do not double-count subtotals (`SUBTOTAL(9,...)` skips nested `SUBTOTAL` cells, but still double-counts ordinary `SUM` rows inside its range — use `SUBTOTAL` consistently or structured tables).
5. **Check circular references** (Excel: Formulas > Error Checking > Circular References) and verify calculation mode is set to Automatic.
6. **Inspect hidden rows, columns, sheets and active filters**: hidden data can still be included in `SUM` while invisible on screen.
7. **Trace precedents and dependents** on key output cells; confirm units and sign conventions.
8. **Cross-foot** tables: sum of row totals must equal sum of column totals.

## Pitfalls
- Wrapping formulas in `IFERROR(..., 0)` silently turns broken lookups into zero.
- Manual calculation mode leaving stale numbers on screen.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
