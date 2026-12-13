# Money and decimals: full method, failure modes, completion

## Method

1. Inventory every amount: columns, fields, API payloads, events, caches,
   spreadsheets, provider requests and responses, and every arithmetic
   expression on them. For each, write type, unit (minor or major), scale,
   currency source and whether it is a source value or derived. Anything
   whose unit or currency nobody can state from code is a finding.
2. Choose one internal representation: a money value with currency plus
   integer minor units (or a decimal with fixed scale), made a type so
   adding different currencies or mixing raw numbers fails to compile or
   raises. Use bigint-capable integers wherever amounts can exceed 2^53 or
   use high exponents. Keep higher-precision intermediate values (unit
   prices, rates, percentages) as decimals with their own documented scale.
3. Build an exponent table per currency from ISO 4217 and a separate
   conversion table per provider and per file format. Convert only at
   those boundaries, with tests for a 0-digit, a 3-digit and an exception
   currency such as ISK.
4. Write the rounding policy as data the code reads: for each computed
   amount (unit price times quantity, line tax, document tax, discount,
   fee, FX conversion, interest, proration) name the mode, the target
   scale and the rounding point. Get the tax rules from the jurisdiction or
   finance, not from a library default. Route every computation of the
   same quantity through one function so checkout, invoice, refund and
   reporting agree.
5. Replace every division that distributes a fixed money total by allocation
   (unit prices and rate conversions get their own scale and rounding
   policy instead). Spread order-level
   discounts and taxes over lines proportionally with a remainder rule and
   store the per-line result. Make refunds reverse stored allocations
   (original line amounts, discounts and taxes) instead of recomputing from
   current prices or rates. For negative amounts allocate the magnitude and
   reapply the sign.
6. Make currency conversion a recorded event: exact decimal rate, rate
   source and time, source amount, converted amount and rounding mode.
   Decide whether reports convert per transaction or per total and keep
   rounding residues in an explicit account.
7. Make storage and wire types exact: `numeric(p, s)` or integer columns
   with a currency column and checks (scale, non-null, no `NaN`); ORM and
   driver mappings to decimal types; JSON amounts as strings or as integers
   in documented minor units with the currency beside them; never `float`,
   `double`, `real` or PostgreSQL `money` for amounts.
8. Migrate existing inexact data deliberately. Convert floats through
   their shortest decimal string with an explicit rounding into the target
   scale, compare old and new totals per account and per document, record
   every changed row, and reconcile against provider records before
   switching reads. Treat the type change as a live schema migration.
9. Format and parse only at the edges, from the exact value, with an
   explicit rounding mode in the formatter and a locale-aware parser or a
   canonical input format. Apply cash rounding only where the payment
   method requires it and book the difference.
10. Test the mechanism, not just examples: property tests that allocations
    sum to the total and that each share differs from its exact proportional
    value by less than one unit (only equal splits also differ from each
    other by at most one unit), that refunding all lines in any order restores the original charge and any
    subset equals the sum of its stored allocations, and that conversions to and
    from provider units round-trip; table tests for tie values under each
    rounding mode, for `19.99 * 100`, for every exponent class and provider
    exception, for values beyond 2^53, and for localized input; and
    reconciliation tests that compare per-line and per-document totals
    under the chosen policy.

## Boundaries and failure modes

The common failures are money in floats anywhere in the path, including a
float hidden in an ORM mapping, a JSON parser or a spreadsheet export;
converting to cents by truncating a float product; `toFixed` or
`Math.round(x * 100) / 100` as the rounding rule; a rounding mode inherited
from a default nobody chose; the same total computed with per-line rounding
in one path and per-document rounding in another; `total / n` per share
instead of allocation; refunds recomputed from current prices, discounts
or rates instead of the stored original allocation; `* 100` for every
currency; using the ISO exponent where the provider has its own rule;
amounts without a currency, or a global "default currency" assumption that
breaks at the second currency; adding converted amounts from different
days as if they were one rate; inverting a rounded exchange rate;
`BigDecimal.equals` or serialised strings compared across scales;
`new BigDecimal(double)` and `Decimal(float)`; unbounded division without a
scale; integer overflow and JSON precision loss for large or crypto
amounts; PostgreSQL `money` and `NaN` in `numeric`; formatting before the
last step and parsing localized input with `parseFloat`; cash rounding
applied to the price; and ledgers that edit amounts in place so a cent of
drift can never be traced.

Making a charge or payout safe to retry belongs to the idempotent
operations skill; publishing payment events reliably to the transactional
outbox skill; multi-step payment flows with refunds as compensations to the
saga skill; changing an amount column's type under traffic to the live
schema migration skill; changing an API's amount format or unit to the API
contract skill; wrapping amounts in parsed domain types at boundaries to
the data invariants skill; generators and sum-back properties to the
property-based testing skill; billing periods, proration windows and rate
timestamps to the time and time zone skill. Choosing tax rates, legal
invoicing requirements, accounting standards, pricing strategy and display
localisation (symbols, grouping, word order) are out of scope; record the
rules finance or law gives you instead of inventing them.

Completion means every amount has a known currency, unit and scale; no
float touches an amount from input to ledger; exponent tables exist per
currency and per provider with tests for each exponent class and known
exceptions; a written rounding policy names mode, scale and rounding point
for every computed amount and all paths share it; every split, discount
spread and refund uses stored allocations that sum to the whole; every
conversion records an exact rate with source and time; storage, ORM and
wire types are exact with constraints; legacy data was migrated and
reconciled; formatting and parsing happen only at the edges; and property,
tie, exponent, overflow and reconciliation tests run in CI.
