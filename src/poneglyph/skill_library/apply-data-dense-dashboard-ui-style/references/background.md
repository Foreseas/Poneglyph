# Background: data-dense dashboards

## Notes
Dense dashboards serve repeated, expert use. Density comes from removing chrome, not from shrinking text below legibility. Every number needs context: unit, comparison period and data freshness.

## Result format
Board wireframe description (rows and card order), token table, table spec (columns, alignment, precision, sorting), chart choices per metric with reason, and accessibility notes (non-color status, text alternatives).

## Failure cases
- Stakeholders want 30 KPIs above the fold: group into tabs or a drill-down; keep 4-6 headline KPIs.
- Real-time updates: announce only significant changes via a polite live region, never every tick.

## Sources (checked 2026-12-13)
- WCAG 2.2 SC 1.4.1, 1.4.10 (exception for data tables), 1.4.11, 1.4.13, 2.5.8: https://www.w3.org/TR/WCAG22/
- MDN font-variant-numeric (tabular-nums).
- Okabe and Ito, color-universal design palette (color-blind safe categorical colors).
- Status colors' contrast computed with the WCAG formula.
