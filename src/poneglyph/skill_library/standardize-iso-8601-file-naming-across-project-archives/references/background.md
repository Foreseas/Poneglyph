# Standardize ISO 8601 file naming across project archives: background

## Notes
Archival institutions (Library of Congress, Stanford Libraries, NARA) recommend ISO 8601 dates and restricted ASCII character sets to ensure files remain readable across operating systems decades later.

## Result format
A documented 1-line naming schema, 5 concrete examples, and a verified batch of renamed files.

## Failure cases
- Existing links or spreadsheet references point to old filenames—update links or apply the convention only to new/archived files.
- Multiple files share the same date and type—append a zero-padded sequence (`_001`, `_002`) or short descriptor.
- macOS/Windows case-insensitivity collisions—note that lowercasing existing mixed-case files (e.g., `Report.pdf` and `report.pdf`) can itself create target collisions, so check for case-folded duplicates before running batch renames.

## Sources (checked 2026-12-23)
- ISO 8601 Date and Time Format Standard: https://www.iso.org/iso-8601-date-and-time-format.html
- Stanford Libraries — Data Best Practices: Name Files: https://guides.library.stanford.edu/data-best-practices/name-files
