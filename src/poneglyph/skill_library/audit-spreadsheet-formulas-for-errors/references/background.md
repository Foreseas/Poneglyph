# Audit spreadsheet formulas for errors: background

## Notes
Most spreadsheet mistakes come from partial ranges, copy-paste overrides and hidden rows, not complex maths.

## Result format
Audit log (sheet | cell | issue | impact | fix) plus a reconciliation check of key totals.

## Failure cases
- Protected workbook without password: audit visible values and note formulas could not be inspected.
- External links to unavailable workbooks: break or refresh links with the owner.

## Sources (checked 2026-12-20)
- Microsoft Support, detect errors in formulas and formula auditing tools (support.microsoft.com)
- European Spreadsheet Risks Interest Group (EuSpRIG), best practice guidance (eusprig.org)
