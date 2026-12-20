# Split text into columns: background

## Notes
Splitting is often the first step of cleaning imported lists. Keeping key columns as text avoids silent data loss.

## Result format
The split columns, the method used, and a list of rows that did not split as expected.

## Failure cases
- Mixed separators: normalise first with SUBSTITUTE.
- Quoted fields containing the delimiter: use Power Query or a CSV parser.
- Wrong date conversion: undo, set column type to Text, redo.

## Sources (checked 2026-12-18)
- Microsoft Support, split text into different columns with the Convert Text to Columns Wizard (support.microsoft.com)
- Microsoft Support, TEXTSPLIT, TEXTBEFORE, TEXTAFTER (support.microsoft.com)
- Google Docs Editors Help, split text into columns (support.google.com/docs)
