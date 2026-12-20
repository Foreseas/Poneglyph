---
name: use-conditional-formatting
description: "use this when highlighting values in Excel, LibreOffice Calc or Google Sheets automatically: built-in rules, formula-based rules with correct relative and absolute references, highlighting whole rows, duplicates, dates and thresholds, colour scales and data bars, rule order and performance. Not for pivot tables or charts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "office, conditional-formatting, excel, spreadsheet, google-sheets, highlighting"
  example-task: "Highlight overdue tasks in red and tasks due this week in yellow across the whole row."
---
# Use conditional formatting

## Steps
1. **Select the target range first** (e.g. A2:F200) — the active cell is the reference point for formulas.
2. **Built-in rules** for simple cases: greater/less than, text contains, dates occurring, duplicates, top/bottom N.
3. **Formula rules** for anything else (Excel: Home > Conditional Formatting > New Rule > Use a formula; Sheets: Format > Conditional formatting > Custom formula):
   - formula must return TRUE/FALSE and is written for the top-left cell of the range;
   - **whole row by a column**: `=$E2<TODAY()` (column locked with `$`, row relative);
   - due in the next 7 days (exclusive upper bound, since `<=TODAY()+7` spans 8 dates): `=AND($E2>=TODAY(),$E2<TODAY()+7)` (or use calendar-week bounds if you want Monday–Sunday);
   - ignore blanks: `=AND($E2<>"",$E2<TODAY())`.
4. **Colour scales / data bars / icon sets** for magnitude; keep them for one metric per column.
5. **Rule order**: rules are evaluated top to bottom; in Excel use "Stop If True" for exclusive rules.
6. **Manage rules**: check "Applies to" ranges; copying cells creates fragmented duplicate rules — clean them.
7. **Accessibility**: do not rely on colour alone; add a status column or icons.

## Pitfalls
- Wrong `$` placement so the rule checks the wrong cells.
- Dates stored as text never match date rules.
- Hundreds of fragmented rules slow large workbooks.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
