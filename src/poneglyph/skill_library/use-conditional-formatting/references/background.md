# Use conditional formatting: background

## Notes
Relative references in conditional formatting formulas shift from the top-left cell of the applied range, just like a formula filled down and across.

## Result format
Rule list (applies to | rule/formula | format | order) and a short test with sample rows.

## Failure cases
- Rule does nothing: test the formula in a helper column first.
- Highlights shifted by one row: the selection started at a different row than the formula assumes.
- Sheets vs Excel differences: Sheets custom formulas use the same syntax but no 'Stop If True'; order rules carefully.

## Sources (checked 2026-12-17)
- Microsoft Support, use formulas to apply conditional formatting (support.microsoft.com)
- Google Docs Editors Help, use conditional formatting rules (support.google.com/docs)
- LibreOffice Help, Conditional Formatting (help.libreoffice.org)
