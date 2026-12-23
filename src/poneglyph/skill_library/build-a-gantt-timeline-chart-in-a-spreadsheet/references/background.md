# Build a Gantt timeline chart in a spreadsheet: background

## Notes
Grid-based conditional-formatting Gantt sheets are easier to maintain collaboratively in Google Sheets, while stacked-bar charts export cleaner vector visuals for slide decks.

## Result format
A formula-driven spreadsheet with a Task Table, visual Gantt timeline, status color legend, and landscape PDF export.

## Failure cases
- Horizontal axis shows raw serial numbers (e.g., 46379) instead of dates—apply a short date number format (`yyyy-mm-dd` or `mmm dd`) to the axis.
- Weekend days inflate working-day durations—use `NETWORKDAYS(Start, End)` for effort tracking while keeping calendar dates for the visual bar.
- Tasks shift and dependencies break—link dependent start dates via `=D2+1` so downstream bars cascade automatically.

## Sources (checked 2026-12-23)
- Microsoft Support Present Data in a Gantt Chart in Excel: https://support.microsoft.com/en-us/office/present-your-data-in-a-gantt-chart-in-excel-f8910ab4-ceda-4521-8207-f0fb34d9e2b6
- Google Docs Editors Conditional Formatting Rules: https://support.google.com/docs/answer/78413
- LibreOffice Calc Bar Charts Documentation: https://help.libreoffice.org/latest/en-US/text/schart/01/type_column_bar.html
