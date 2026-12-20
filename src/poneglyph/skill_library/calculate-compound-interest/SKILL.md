---
name: calculate-compound-interest
description: "use this when you need to calculate or explain how money grows over time: compound interest with regular contributions, effective vs nominal rates, inflation-adjusted real returns, the rule of 72, and spreadsheet formulas such as FV, PMT and RATE. Not for comparing bank offers or loans."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "finance, compound-interest, savings-plan, inflation, spreadsheet-formulas, financial-math"
  example-task: "How much is 200 euros per month at 5 % per year worth after 20 years, before and after 2 % inflation?"
---
# Calculate compound interest

## When to use / not
- Use for growth calculations and explanations.
- Not for choosing a bank (see compare-savings-accounts) or loan costs (compare-loan-offers-by-effective-rate).

## Formulas
- Lump sum: `FV = PV × (1 + r/n)^(n×t)` with annual rate r, n compounding periods per year, t years.
- Regular contribution P per period at period end: `FV = P × ((1+i)^N − 1) / i` for `i ≠ 0`, and `FV = P × N` when `i = 0` (with i = rate per period, N = number of periods).
- Effective annual rate from nominal: `(1 + r/n)^n − 1`.
- Real return: `(1 + nominal) / (1 + inflation) − 1` (not simply nominal − inflation).
- Rule of 72: doubling time ≈ 72 / rate in %.

## Spreadsheet (Excel, LibreOffice, Google Sheets)
- `=FV(rate; nper; pmt; [pv]; [type])` — payments are negative (money out), result positive.
- `=PMT(rate; nper; pv; [fv])` for the payment needed; `=RATE(nper; pmt; pv; [fv])`; `=NPER(...)`.
- Use rate per period: 5 % nominal APR compounded monthly → `5%/12`; if converting an effective annual rate `r` to monthly, use `(1 + r)^(1/12) − 1` (nper = years × 12).
- Separator is `,` or `;` depending on locale.

## Steps
1. Write inputs with units and period.
2. Convert to per-period rate and count.
3. Calculate nominal FV, then real FV in today's money.
4. Show a small table by year; state assumptions (constant rate, no taxes or fees).

## Pitfalls
- Mixing monthly payments with yearly rates.
- Ignoring fees: 1 % yearly cost reduces long-term results a lot.
- Past returns are not guaranteed future rates; show ranges.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
