---
name: build-a-gantt-timeline-chart-in-a-spreadsheet
description: "use this when creating a visual project timeline (Gantt chart) in Excel, Google Sheets, or LibreOffice Calc using stacked bar charts or conditional formatting without paid PM software. Not for complex resource-leveling critical-path modeling."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, spreadsheets, gantt-chart, project-management, planning"
  example-task: "Create a 12-week project Gantt chart in Excel or Google Sheets with milestones, durations, and a today-marker."
---
# Build a Gantt timeline chart in a spreadsheet

## When to use / not
- Visualizing a 5-to-30-task project schedule for stakeholders who already use spreadsheets and do not need dedicated PM tools.
- Multi-hundred-task engineering schedules with automatic resource leveling and earned-value tracking.

## Steps
1. Create a clean task table with columns: Task Name, Owner, Start Date, End Date, Duration (`=End - Start + 1`), and Status.
2. For a stacked-bar Gantt: either plot actual Start Date + Duration (and set the horizontal axis minimum to the project start date's numeric serial value) OR plot relative Offset (`=Start Date - MIN($C$2:$C$30)`) + Duration (with horizontal axis minimum set to `0`), then set the first series fill to 'No Fill' so bars float cleanly.
3. Reverse the vertical category axis order so Task 1 appears at the top and verify axis bounds match your chosen series type.
4. Alternatively, for a grid Gantt: list daily dates across row 1 with `=AND(G$1>=$C2, G$1<=$D2)`, or for weekly columns use `=AND(G$1<=$D2, G$1+6>=$C2)` so mid-week tasks (e.g., Wednesday) still shade.
5. Mark key milestones (0-day duration) with a separate indicator (such as a distinct diamond/symbol column or dedicated highlight rule, since 0-day bars have zero width) and add a 'Today' marker.
6. Freeze header rows and task-name columns, and test print-to-PDF scaling on landscape orientation.

## Pitfalls
- Hard-coding shaded cells manually instead of using formulas, which breaks the moment a start date slips.
- Forgetting to reverse the Y-axis on stacked bar charts, displaying the timeline upside down.
- Cramming 100 daily columns onto one sheet instead of grouping by week for multi-month projects.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
