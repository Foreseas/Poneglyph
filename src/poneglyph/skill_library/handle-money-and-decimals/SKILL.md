---
name: handle-money-and-decimals
description: "Use this when code stores, computes, rounds, splits, refunds, converts, formats or sends monetary amounts or other exact decimal quantities, or when totals do not add up, a split loses a cent, an amount is 100 times wrong or two systems disagree by a cent. Gives every amount a currency and an explicit scale, computes in integer minor units or a true decimal type instead of binary floats, takes each currency's exponent from ISO 4217 and each provider's own wire rules, chooses the rounding mode and rounding point on purpose, splits totals, discounts and refunds with an allocation that always sums back to the whole, converts currencies once with a recorded rate, keeps storage, JSON and database types exact, and proves it with sum-back, tie and exponent tests."
metadata:
  version: "1.1.1"
  tags: "money, monetary-amount, money-type, money-pattern, currency, currency-code, iso-4217, minor-units, minor-unit, smallest-currency-unit, cents, pennies, amount-in-cents, exponent, currency-exponent, zero-decimal-currency, three-decimal-currency, jpy, krw, isk, ugx, bhd, kwd, jod, tnd, clf, decimal, decimals, decimal-type, exact-decimal, fixed-point, bigdecimal, java-bigdecimal, python-decimal, quantize, decimal-js, big-js, dinero, numeric, postgres-numeric, postgres-money-type, float-money, floating-point-money, float-for-currency, double-for-money, ieee-754, 0-1-plus-0-2, penny-drift, off-by-one-cent, cent-off, lost-penny, rounding, rounding-mode, round-half-even, bankers-rounding, round-half-up, half-expand, tie-breaking, rounding-order, round-per-line, round-per-invoice, tax-rounding, vat-rounding, sales-tax, line-item-tax, invoice-total-mismatch, totals-dont-add-up, sum-of-lines-not-equal-total, allocate, allocation, split-payment, split-bill, installments, pro-rata, proration, largest-remainder, remainder-cent, revenue-share, marketplace-payout, commission, platform-fee, discount-allocation, coupon-split, partial-refund, refund-rounding, currency-conversion, exchange-rate, fx-rate, fx-conversion, inverse-rate, cash-rounding, swiss-rounding, rounding-increment, tofixed, math-round, intl-numberformat, parsefloat-amount, localized-amount-parsing, number-overflow, max-safe-integer, bigint-money, json-number-precision, amount-as-string, wei, satoshi, crypto-decimals, ledger, double-entry, reconciliation, balance-mismatch, stripe-amount, payment-amount, checkout-total, invoice-math, pricing-math"
  requires: "code-reading, test-execution"
  example-task: "Our shop stores prices as float in Postgres and computes cart totals in JavaScript numbers; finance reports invoices whose VAT does not equal the sum of line VAT, a three-way split payout that loses a cent, Japanese customers charged 100 times too little through Stripe, and partial refunds that do not match the original discount. Fix the representation, rounding rules, allocation and provider conversion, migrate existing data, and add tests that would have caught each bug."
  resources: "references/money-decision-tables.md, references/knowledge.md, references/method-and-failure-modes.md"
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without and 19/20 with the previous version"
---

# Handle money and decimals

Use when code stores, computes, rounds, splits, refunds, converts, formats or sends monetary amounts or other quantities that must be exact in base ten: prices, carts, taxes, discounts, subscriptions, payouts, refunds, ledgers, exchange rates, provider requests, token amounts, unit prices with extra decimals. Also when totals do not add up, a split loses a cent, an amount is 100 or 1000 times wrong, `19.999999999999996` shows up, or a refund does not match the charge.

Inputs: every place an amount is created, stored, computed or sent; currencies and providers; tax, discount, refund and rounding rules; languages, databases and wire formats. Output: representation with currency and scale, exponent tables, a written rounding policy, an allocation rule per split, a conversion rule, exact storage and wire types, a migration plan, tests.

## Decision rules

- Never keep an amount in a binary float: use integer minor units or a decimal type with fixed scale; construct decimals from strings or integers, not floats.
- The currency exponent is data (ISO 4217: JPY 0, KWD 3), and each provider has its own exponent table. Never hard-code `* 100`.
- JavaScript numbers are exact only to 2^53 - 1: use `BigInt` or strings for large or 18-decimal token amounts and send them as JSON strings.
- Write the rounding policy as data: mode, scale and rounding point per computation, one function per quantity for every code path. Take tax rules from finance or law.
- A split of a fixed total is an allocation: nonnegative weights with a positive sum, integer remainders, deterministic tie-break, computed once and stored.
- Refunds reverse stored allocations; they never recompute from current prices or rates.
- Currency conversion is a recorded event (exact rate, source, time, source and converted amounts); never invert a rounded rate.
- Storage and wire types are exact: `numeric(p, s)` plus currency, validated before the database coerces the scale; never `money`, `float`, `real`.
- Format and parse only at the edges, with an explicit rounding mode and a locale-aware parser; cash rounding is a separate booked step.
- Ledgers append reversing postings and reconcile per currency against provider reports.

## Method

1. Inventory every amount with type, unit, scale and currency source; anything unclear is a finding.
2. Choose one money type, build exponent tables, write the rounding policy, replace distributing divisions by allocation.
3. Make conversion, storage and wire formats exact; migrate inexact data with old-versus-new totals per account.
4. Test the mechanism: allocations sum to the total, refunding all lines restores the charge, tie values per mode, `19.99 * 100`, every exponent class, values beyond 2^53, localized input.

Full text: [background knowledge](references/knowledge.md), [method and failure modes](references/method-and-failure-modes.md), [decision tables](references/money-decision-tables.md).

## Pitfalls

- A float hidden in an ORM mapping, JSON parser or spreadsheet export; truncating a float product to cents.
- Per-line rounding in one path and per-document rounding in another; `total / n` instead of allocation.
- `BigDecimal.equals` across scales; `new BigDecimal(double)`; `Decimal(float)`; unbounded `divide`.
- Amounts without a currency; adding converted amounts from different days.

Done when every amount has currency, unit and scale, no float touches an amount, exponent tables and the rounding policy exist and are shared by all paths, splits and refunds use stored allocations, conversions record the rate, storage and wire types are exact, legacy data is reconciled, and the tests run in CI.
