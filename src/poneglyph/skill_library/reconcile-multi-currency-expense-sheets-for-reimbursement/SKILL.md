---
name: reconcile-multi-currency-expense-sheets-for-reimbursement
description: "use this when converting foreign-currency travel receipts into a single reimbursement currency with auditable exchange rates and bank fees. Not for corporate statutory accounting or multi-entity consolidation."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, spreadsheets, expenses, currency, reimbursement"
  example-task: "Convert 18 receipts in EUR, GBP, and JPY into USD for an employee travel expense report."
---
# Reconcile multi-currency expense sheets for reimbursement

## When to use / not
- You have receipts in multiple currencies and need an auditable reimbursement sheet matching card statements.
- You are preparing statutory financial statements or VAT returns under local GAAP/IFRS.

## Steps
1. Separate cash receipts from corporate or personal card transactions in distinct columns with ISO 4217 currency codes (EUR, USD, JPY).
2. Follow your employer's or tax authority's reimbursement policy first; for card purchases, use the exact settled home-currency amount from the card statement—adding any foreign-transaction fee separately ONLY if it is billed as a separate line rather than already included in the settled amount.
3. For cash expenses, apply the policy-approved daily reference rate source (e.g., ECB daily reference rate, using the most recent prior published business-day rate for weekends/holidays) and document the exact formula when cross-converting through EUR (for ECB EUR-based quotes: `USD = JPY * (USD_per_EUR / JPY_per_EUR)`).
4. Keep original foreign amounts, FX rate, converted base amount, and separate bank fee columns unmerged so reviewers can audit every formula.
5. Total by expense category, attach matching receipt images numbered to row IDs, and note any rounding variance above 0.05 in base currency.

## Pitfalls
- Using today's live exchange rate for receipts from weeks earlier, which creates unjustified discrepancies against card statements.
- Double-counting dynamic currency conversion (DCC) markups by applying an extra FX conversion to a receipt already billed in home currency.
- Hardcoding converted numbers instead of formulas, preventing reviewers from verifying the math.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
