---
name: reconcile-small-business-bank-statements-monthly
description: "use this when closing a monthly bookkeeping cycle for a solo or small business by matching every bank and card transaction against invoices, receipts, and ledger balances before tax filing. Not for initial chart-of-accounts setup or corporate IFRS consolidation."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "business, bookkeeping, reconciliation, accounting, finance"
  example-task: "It is the 3rd of the month and you want to reconcile last month's business checking account and credit card statements before sending files to your tax advisor."
---
# Reconcile small-business bank statements every month

## When to use / not
- Use on a fixed monthly cadence (e.g., days 1–5 of the new month) to keep books audit-ready and catch billing errors early.
- Not for setting up bookkeeping software from scratch (see set-up-small-business-bookkeeping-workflow).

## Steps
1. Download the official **monthly PDF bank statement** (and business credit card / PayPal / Stripe statements) plus the CSV export for the exact calendar month.
2. Confirm the **opening balance** matches last month's reconciled closing balance to the exact cent—never skip an unexplained opening discrepancy.
3. Match every **outgoing payment** to a valid **source document (Beleg)** showing supplier, date, amount, and VAT breakdown; flag any missing invoice immediately and request a copy while it is fresh.
4. Match every **incoming payment** to issued customer invoices (accounting for payment-processor fees—record gross revenue and fees separately, not net payouts alone) and flag overdue receivables.
5. Categorize non-operating movements explicitly: owner draws/contributions (**Privatentnahme / Privateinlage**), internal transfers between own accounts, and tax prepayments so they do not distort profit.
6. Reconcile **adjusted book balance = adjusted bank balance** by listing outstanding payments, deposits in transit, and bank-only entries (fees/interest), carrying verified timing items forward into next month; **lock the month only once unexplained variance is 0.00**, and archive records by statutory record-type retention class.

## Pitfalls
- Booking net Stripe/PayPal payouts as revenue without recording the gross invoice and merchant fee separately.
- Waiting until year-end to chase missing SaaS/travel receipts, when portals have expired or memories faded.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
