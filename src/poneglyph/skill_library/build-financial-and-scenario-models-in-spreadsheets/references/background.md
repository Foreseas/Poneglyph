# Build financial and scenario models in spreadsheets: background

## Notes
Following recognized modeling standards (such as FAST: Flexible, Appropriate, Structured, Transparent) makes a workbook readable by someone else six months later.

## Result format
Workbook architecture spec (tab layout, assumption table, core formulas, scenario toggle design, sensitivity matrix, error-check row).

## Failure cases
- Model produces implausible hockey-stick growth: add a sanity-check ratio block (implied market share, revenue per employee, payback months) to expose unrealistic assumptions immediately.
- Stakeholders accidentally overwrite formula cells: lock calculation/output cells and leave only input cells unlocked with data validation.

## Sources (checked 2026-12-20)
- FAST Standard Organisation, The FAST Modeling Standard (fast-standard.org)
- ICAEW, Twenty Principles for Good Spreadsheet Practice (icaew.com)
