# Read spreadsheet files safely: result format and failure cases

## Result format

Return file type, sheet, epoch, logical counts and rejection counts with coordinates and rule names, excluding raw personal data. Test leading zeros, both epochs, serial 60, stale formulas, merges, hidden sheets, sparse extremes and repeated ODS rows.

## Failure cases

- If dimensions disagree with observed coordinates, reject or recompute them within the same caps. Avoid blindly resetting dimensions and scanning an unbounded range.
- On parser error, unsupported features or quota breach, abort the worker, discard staged rows and return a bounded diagnostic. Never retry by removing limits.

## Sources

- [Python ZIP resource limits](https://docs.python.org/3.12/library/zipfile.html)
- [openpyxl read-only mode](https://openpyxl.readthedocs.io/en/stable/optimized.html)
- [Workbook loading flags](https://openpyxl.readthedocs.io/en/stable/api/openpyxl.reader.excel.html)
- [Date systems](https://openpyxl.readthedocs.io/en/stable/datetime.html)
- [OpenDocument 1.3 Part 3 cell schema](https://docs.oasis-open.org/office/OpenDocument/v1.3/os/part3-schema/OpenDocument-v1.3-os-part3-schema.html)
- [openpyxl XML security guidance](https://openpyxl.readthedocs.io/en/stable/)
