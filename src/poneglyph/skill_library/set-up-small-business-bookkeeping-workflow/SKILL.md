---
name: set-up-small-business-bookkeeping-workflow
description: "use this when establishing a clean monthly bookkeeping routine for a freelancer, sole proprietor or micro-business: opening a dedicated business bank account, capturing receipts digitally in compliance with audit rules, mapping income/expense categories, reconciling bank statements monthly and setting aside tax reserves. Not for corporate IFRS consolidation or binding tax advice."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "finance, bookkeeping, small-business, accounting, freelancing, admin"
  example-task: "Set up a monthly bookkeeping workflow, folder structure and tax-reserve routine for a newly registered German Kleinunternehmer."
---
# Set up small business bookkeeping workflow

## When to use / not
- Use for designing a repeatable, audit-ready bookkeeping process for a solo or micro-business.
- Not for complex multi-entity corporate consolidation or formal tax representation (consult a certified tax advisor / Steuerberater).

## Steps
1. **Separate business and personal finances from day one**: use a dedicated business bank account and card so every transaction on the statement is business-related (simplifies reconciliation and audits dramatically).
2. **Verify your accounting basis**: confirm whether you use cash-basis accounting (DE: Einnahmenüberschussrechnung / EÜR) or double-entry accrual bookkeeping (DE: Bilanzierung), and whether you are VAT-registered or exempt (e.g. DE § 19 UStG Kleinunternehmer).
3. **Capture every receipt digitally immediately (preserving original e-invoices)**: scan paper receipts (thermal paper fades!) and retain original structured e-invoices (XRechnung XML / ZUGFeRD) unchanged alongside PDFs for online subscriptions using consistent `YYYY-MM-DD_Vendor_Amount` names with GoBD-compliant immutability/archiving.
4. **Keep a simple, consistent category map**: align expense buckets to your tax form (e.g. software/tools, hardware/assets, marketing, professional services, travel, bank fees, office) and flag capital assets above local depreciation thresholds (DE: GWG threshold €800 net).
5. **Run a 30-minute monthly close**: match every bank-statement line 1:1 to an invoice or receipt, chase missing supplier invoices immediately, and mark paid vs unpaid customer invoices.
6. **Automate tax reserves based on estimated actual liability**: model your expected marginal income tax, trade tax (Gewerbesteuer) and advance prepayments (plus 100 % of net collected VAT if VAT-registered) rather than relying blindly on a single fixed percentage, and move reserves into a separate sub-account after each payment.
7. **Track statutory filing and retention dates**: calendar VAT returns, advance prepayments and annual filings; under **DE § 147 AO**, distinguish **6 years** for commercial/business letters (Handels-/Geschäftsbriefe), **8 years** for accounting vouchers/invoices (Buchungsbelege), and **10 years** for books, records, annual financial statements and inventories.

## Pitfalls
- Mixing groceries and client payments in one personal checking account, turning year-end tax prep into a multi-day forensic dig.
- Spending collected VAT or pre-tax profit as if it were net personal income.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
