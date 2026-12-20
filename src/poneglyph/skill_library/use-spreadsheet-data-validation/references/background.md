# Use spreadsheet data validation: background

## Notes
Validation prevents errors at entry, which is cheaper than cleaning data later (see clean-spreadsheet-data). Named ranges make lists easy to maintain.

## Result format
A validation setup list (range | rule | source list | input message | error message), plus a note on existing invalid values found.

## Failure cases
- Dropdown empty: the source range moved or the named range is broken.
- Dependent list shows nothing: named range name does not match the first value.
- Users paste invalid data: combine with sheet protection and periodic checks.

## Sources (checked 2026-12-18)
- Microsoft Support, apply data validation to cells (support.microsoft.com)
- Google Docs Editors Help, data validation (support.google.com/docs)
- LibreOffice Help, Validity (help.libreoffice.org)
