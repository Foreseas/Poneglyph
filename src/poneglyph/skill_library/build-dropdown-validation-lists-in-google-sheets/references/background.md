# Build dropdown validation lists in Google Sheets: background

## Notes
Google Sheets automatically ignores blank cells at the bottom of a range-backed dropdown list, so pointing to `A2:A50` gives room for growth without blank menu items.

## Result format
Main sheet columns constrained by range-backed dropdowns, protected `Lists` tab, zero red invalid-entry flags remaining.

## Failure cases
- Users paste values from another sheet and overwrite the validation rule—remind users to use Paste Special -> Values Only (`Ctrl+Shift+V`), or re-apply the rule periodically.
- Need dependent (cascading) dropdowns (Category -> Subcategory)—use a helper lookup range with `FILTER` per row or Apps Script `onEdit`, noting that standard range validation is single-level.
- Renaming an existing option in `Lists` flags old rows invalid—update old rows via Find & Replace immediately after renaming.

## Sources (checked 2026-12-23)
- Google Docs Editors Help Create an In-Cell Dropdown List: https://support.google.com/docs/answer/186103
- Google Docs Editors Help Protect, Hide, and Edit Sheets: https://support.google.com/docs/answer/1218656
