---
name: build-financial-and-scenario-models-in-spreadsheets
description: "use this when building a multi-period budget, business case, unit-economics or sensitivity model in Excel or Google Sheets: separating inputs, calculations and outputs, eliminating hardcoded constants inside formulas, adding base/best/worst scenario switches, building cross-foot error checks and formatting for easy auditing. Not for quick 1-sheet tax summaries or formula debugging alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "spreadsheets, financial-modeling, excel, google-sheets, scenarios, finance"
  example-task: "Build a 24-month SaaS pricing and runway model with Base, Conservative and Upside scenario toggles and a sensitivity table."
---
# Build financial and scenario models in spreadsheets

## When to use / not
- Use for constructing structured multi-period financial, pricing, ROI or scenario models in spreadsheets.
- Not for auditing an existing broken workbook (see audit-spreadsheet-formulas-for-errors) or simple 1-sheet income/expense tax summaries (see design-one-sheet-financial-summaries).

## Steps
1. **Separate Inputs, Calculations and Outputs cleanly**: place all editable assumptions in one dedicated block/tab (styled distinctly, e.g. blue text) and never bury magic numbers inside formulas.
2. **Keep time periods consistent across every sheet**: use identical column indices for months/quarters/years so formulas stay readable and copyable horizontally.
3. **Write short, transparent formulas**: favor explicit helper rows (`Revenue`, `COGS`, `Gross Margin`) over deeply nested 6-layer `IF` formulas; avoid volatile functions (`INDIRECT`, `OFFSET`) that slow recalculation and break traceability.
4. **Build explicit scenario switches**: define a `Scenario` selector cell (`1 = Conservative`, `2 = Base`, `3 = Upside`) driving assumption rows via `INDEX`/`CHOOSE` so the entire model updates dynamically.
5. **Add a 2-variable sensitivity table**: test the two biggest drivers (e.g. conversion rate vs churn, or unit price vs volume) on the key output metric (net profit, NPV or cash trough).
6. **Wire automated integrity checks**: add a visible top banner checking that balance sheets balance (`Assets - Liab - Equity = 0`), subtotals reconcile across tabs and no `#REF!`/`#DIV/0!`/`#VALUE!` errors exist.
7. **Document units, currency and date basis** clearly in row labels and header notes (`EUR thousands`, `excl. VAT`, `cash basis`).

## Pitfalls
- Hardcoding growth rates or tax percentages inside formulas (`=B12*1.19`) so changing an assumption leaves stale numbers behind.
- Circular references enabled silently without documenting why or providing a circuit-breaker switch.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
