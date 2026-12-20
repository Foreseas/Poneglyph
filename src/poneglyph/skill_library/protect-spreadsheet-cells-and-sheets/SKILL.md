---
name: protect-spreadsheet-cells-and-sheets
description: "use this when a spreadsheet is shared or filled in by others and formulas or structure must not be changed by accident: unlocking input cells, protecting sheets and workbook structure, allowing specific actions, protecting ranges for certain editors in Google Sheets, and understanding that sheet protection is not encryption. Not for data validation rules."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "office, sheet-protection, locked-cells, spreadsheet, excel, shared-files"
  example-task: "Protect a budget template so colleagues can only type into the input cells."
---
# Protect spreadsheet cells and sheets

## Excel / LibreOffice Calc
1. **All cells are locked by default**, but locking only takes effect when the sheet is protected.
2. **Unlock input cells**: select them > Format Cells > Protection > untick Locked (Calc: Cell Protection > untick Protected).
3. **Protect the sheet**: Review > Protect Sheet; choose allowed actions (select locked/unlocked cells, sort, filter, format). Optional password.
4. **Protect workbook structure** to prevent adding, deleting, renaming or moving sheets.
5. **Hide formulas** (Format Cells > Protection > Hidden) so they are not shown in the formula bar.
6. **Test** as a user: try editing locked and unlocked cells.

## Google Sheets
- Data > Protect sheets and ranges; choose who can edit (only you, custom list) or show a warning.

## Limits
- Sheet protection prevents accidental changes; it is **not strong security**. Passwords can be removed with tools. For confidentiality use file encryption (e.g. Excel "Encrypt with Password", which uses strong encryption) or access control on the storage.
- Protection does not stop copying of values unless restricted otherwise.

## Pitfalls
- Forgetting to unlock input cells before protecting — nothing can be edited.
- Lost passwords: store them safely.
- Macros or scripts may fail if they write to protected sheets.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
