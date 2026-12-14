---
name: apply-data-dense-dashboard-ui-style
description: "use this when designing analytics or operations dashboards, admin consoles, trading screens and data tables that must show a lot of data at once: compact spacing, tabular numerals, KPI cards, chart and color rules, status without color alone, target sizes in dense layouts. Not for marketing pages or calm low-density tools (sibling styles: minimal Swiss, Material 3)."
metadata:
  version: "1.0.1"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  variant-family: "ui-visual-style"
  variant: "dashboard-data-dense"
  resources: "references/background.md"
  tags: "ui-visual-style, variant-dashboard-data-dense, dashboard-design, data-dense-ui, data-tables, kpi-cards, data-visualization"
  example-task: "Redesign an operations dashboard with 12 KPIs, a sortable table and trend charts so numbers scan fast and status is not color-only."
---

# Apply the data-dense dashboard UI style
## When to use / not

Use for expert users who monitor or compare many numbers: BI, finance, ops, admin and trading screens. Siblings: marketing pages -> design-websites; sparse tools -> a minimal/Swiss style; Android app shell -> a Material 3 style.

## Tokens

| Token | Value |
| --- | --- |
| Base font | 13-14px UI sans, 12px minimum for secondary labels; numbers with font-variant-numeric: tabular-nums |
| Spacing | 4px grid: 4, 8, 12, 16, 24; card padding 12-16px |
| Table rows | 32-40px (compact 28px only with 24px targets kept) |
| Color | Neutral chrome (grays); color reserved for data and status; one highlight color |
| Status | success #15803d, warning #b45309, danger #b91c1c on white (all >= 4.5:1), always with icon or text |

## Layout rules

1. Top row: 4-6 KPI cards: label, value with unit, delta with sign and period ("+3.2% vs last 7 days"), and a freshness timestamp with time zone for the whole board.
2. Right-align numbers, left-align text, align decimals, same precision per column; keep units in headers, not in every cell.
3. Tables are real <table> with <th scope>, sticky header, sortable headers announced with aria-sort.
4. Charts: bar charts start at zero; line charts may not. Prefer direct labels over legends; at most 6-8 categorical colors from a color-blind-safe palette (e.g. Okabe-Ito); sequential palettes for magnitude, diverging only around a meaningful midpoint.
5. Avoid pies with more than 5 slices, dual y-axes and 3D charts.

```css
.num { font-variant-numeric: tabular-nums; text-align: right; }
table { border-collapse: collapse; font-size: 13px; }
th, td { padding: 6px 12px; border-bottom: 1px solid #d4d4d8; }
th { position: sticky; top: 0; background: #fafafa; }
.status::before { content: "\25B2"; } /* plus visible text, not color alone */
```

## Accessibility pitfalls

- Status by color alone fails SC 1.4.1: add icons, text ("Over budget") or patterns.
- Lines, bars and focus states needed to read a chart need 3:1 against neighbors (SC 1.4.11); give each chart a text summary or data table.
- Dense does not exempt targets: keep at least 24x24 CSS px or enough spacing (SC 2.5.8).
- Truncated cell text needs a full-text path that also works by keyboard (not hover-only tooltips, SC 1.4.13).
- Reflow: complex tables are exempt from SC 1.4.10, but the rest of the board must reflow.

## Anti-patterns

Gauges and donuts for every number; red/green as the only distinction; changing scales between small multiples; spinners instead of skeletons for each card; numbers without comparison period.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
