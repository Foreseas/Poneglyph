---
name: lock-formula-cells-in-shared-excel-workbooks
description: "use this when protecting calculation cells from accidental overwrites in shared Excel or Calc templates while keeping designated input cells editable. Not for cryptographic confidentiality of sensitive data."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, excel, spreadsheets, protection, formulas"
  example-task: "Lock all subtotal and lookup formulas in a team budget workbook while leaving monthly input columns editable."
---
# Lock formula cells in shared Excel workbooks

## When to use / not
- Multiple collaborators enter numbers into a spreadsheet template and keep accidentally typing over formulas.
- You need strong security to hide confidential salaries or secrets—worksheet protection is an anti-accident guardrail, not encryption.

## Steps
1. Visually color-code editable input cells (e.g., light blue fill) so users immediately see where they are supposed to type.
2. Select all editable input cells and unlock them (in Excel: Format Cells `Ctrl+1` -> Protection tab -> uncheck 'Locked'; in LibreOffice Calc: Format -> Cells -> Cell Protection tab -> uncheck 'Protected').
3. Verify that all formula cells remain Locked/Protected (in Excel: Home -> Find & Select -> Go To Special -> Formulas; in Calc: View -> Value Highlighting to verify formulas).
4. Turn on sheet protection (in Excel: Review -> Protect Sheet, allowing only needed actions such as 'Select unlocked cells' and 'Sort'/'Use AutoFilter'; in Calc: Tools -> Protect Sheet), and record any optional password securely.
5. Test the protected sheet by typing in one input cell (should succeed) and one formula cell (should block with a warning), then save the password in a team vault.

## Pitfalls
- Turning on Protect Sheet without first unlocking the input cells, which locks the entire sheet read-only.
- Assuming sheet protection secures hidden tabs or passwords from a determined viewer—worksheet passwords can be stripped from `.xlsx` XML.
- Forgetting to leave 'Insert rows' or 'Format cells' enabled when users genuinely need to append rows to a table.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
