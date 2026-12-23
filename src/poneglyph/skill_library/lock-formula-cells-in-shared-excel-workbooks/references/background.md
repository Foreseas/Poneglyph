# Lock formula cells in shared Excel workbooks: background

## Notes
To protect confidential data rather than just formulas, remove sensitive tabs before sharing or use full workbook encryption (File -> Info -> Protect Workbook -> Encrypt with Password).

## Result format
Protected workbook with visually styled unlocked input ranges, locked formula ranges, tested editability, and documented password storage.

## Failure cases
- Users need to expand a structured Excel Table—note that Allow Edit Ranges does NOT automatically let Excel Tables auto-expand on a protected sheet; instead, keep raw input data on an unprotected input sheet feeding a protected summary/calculation sheet.
- Collaborator opens file in an older mobile viewer that ignores partial range permissions—test in Excel for the web if teammates edit in browsers.
- Password lost—store template passwords in the team's password manager before distributing.

## Sources (checked 2026-12-23)
- Microsoft Support — Lock or Unlock Specific Areas of a Protected Worksheet: https://support.microsoft.com/en-us/excel/get-started/lock-or-unlock-specific-areas-of-a-protected-worksheet
- Microsoft Support — Protect a Worksheet: https://support.microsoft.com/en-us/excel/protect-a-worksheet
- LibreOffice Calc Protecting Cells from Changes: https://help.libreoffice.org/latest/en-US/text/scalc/guide/cell_protect.html
