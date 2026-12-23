---
name: reconcile-petty-cash-vouchers-at-month-end-close
description: "use this when auditing and replenishing an imprest petty cash fund at month-end so physical bills/coins plus signed vouchers equal the authorized float. Not for corporate treasury cash-management systems."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "finance, bookkeeping, cash, accounting, controls"
  example-task: "Reconcile a EUR 300 office petty cash box with 14 receipt vouchers and prepare the replenishment entry."
---
# Reconcile petty cash vouchers at month-end close

## When to use / not
- A small business, club, or office maintains an imprest petty cash box and needs clean month-end bookkeeping and fraud controls.
- You are auditing multi-branch retail cash registers or statutory cash-flow statements.

## Steps
1. Assign one single custodian to the locked petty cash box and establish a fixed authorized imprest float (e.g., 200 or 300 in local currency) with a per-purchase cap (e.g., 30–50).
2. Count physical cash on hand by denomination at month-end (ideally with a second witness signing off) and total all numbered petty cash vouchers + attached original receipts for the period.
3. Verify the imprest equation: `Physical Cash Remaining + Total Signed Vouchers = Authorized Float`; if there is a shortage or overage (e.g., EUR 300 float = EUR 190 cash + EUR 105 vouchers -> EUR 5 shortage), investigate immediately and book the approved variance to `Cash Over and Short`.
4. Categorize every voucher by expense ledger code (office supplies, postage, local transit, refreshments) and verify tax/VAT details on receipts so bookkeeping posts clean journal entries.
5. Issue a replenishment check or transfer for `Authorized Float - Physical Cash Remaining` (i.e., valid vouchers PLUS any approved shortage or MINUS any overage—EUR 110 in the example above—to restore physical cash exactly to the EUR 300 float), and stamp reconciled vouchers 'PAID / REPLENISHED'.

## Pitfalls
- Letting staff write informal IOUs or take cash without returning a dated receipt and signed voucher within 48 hours.
- Replenishing the box with a round guess (e.g., 'toss in another 200') instead of matching the exact voucher sum, breaking the imprest control.
- Failing to cancel/stamp reimbursed receipts, allowing accidental double submission next month.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
