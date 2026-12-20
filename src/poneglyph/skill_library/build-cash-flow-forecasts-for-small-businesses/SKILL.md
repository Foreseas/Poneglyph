---
name: build-cash-flow-forecasts-for-small-businesses
description: "use this when a freelancer or small business wants a rolling 13-week weekly cash flow forecast to avoid running out of money: recording cash by expected receipt/payment date rather than invoice date, separating fixed and variable outflows, setting aside tax and VAT reserves, setting a minimum cash buffer, and testing slow-payment scenarios. Not for 12-month budgets or full business plans."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "finance, cash-flow, small-business, liquidity, forecasting, spreadsheet"
  example-task: "Build a 13-week rolling cash-flow sheet for a 5-person design agency."
---
# Build cash flow forecasts for small businesses

## Steps
1. **Start with actual opening bank balance** (real cleared cash, excluding restricted deposits).
2. **Use cash dates, not invoice dates**: an invoice sent on May 1 with 30-day terms (plus typical 10-day delay) is cash in mid-June.
3. **List weekly cash inflows**: confirmed receivables by expected date, recurring retainers, conservative estimate of new sales (labelled separately).
4. **List weekly cash outflows**: payroll and social contributions, rent, software/subscriptions, suppliers, loan repayments, founder's draw, **VAT/GST remittance dates**, quarterly income/corporate tax prepayments, annual bills (insurance, accounting).
5. **Compute weekly net cash flow and closing balance**: `Closing = Opening + Inflows - Outflows`; next week's opening = this week's closing.
6. **Set a minimum cash floor** (e.g. 1–2 months of fixed costs) and highlight any week dipping below it in red.
7. **Run two stress tests**: (a) largest client pays 30 days late; (b) new sales drop 30 % for two months.
8. **Update weekly** (15 minutes): replace forecast with actuals, roll forward one week, investigate variances.

## Pitfalls
- Confusing profit on an income statement with cash in the bank.
- Spending collected VAT or income-tax money as if it were operating cash — keep a separate tax sub-account.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
