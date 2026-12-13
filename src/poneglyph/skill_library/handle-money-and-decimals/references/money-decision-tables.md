# Money decision tables

Background tables for the money skill. Values were checked against the
cited documentation or by running the expression; re-check provider rules
against current provider docs before relying on them.

## 1. Representation

| Situation | Representation | Why |
| --- | --- | --- |
| Amounts in one or many fiat currencies, ordinary sizes | Money value: currency code plus integer minor units (64-bit) | Exact, fast, maps directly to most payment APIs |
| Amounts that can exceed 2^53 minor units in JavaScript, or tokens with 8 to 18 decimals | Currency plus `BigInt` or bigint-backed library; strings on the wire | `Number` is exact only to 9007199254740991; 1 token at 18 decimals is 10^18 units |
| Unit prices, rates, percentages, usage prices finer than the currency | Decimal with its own documented scale (for example 6 decimals) | Must not be rounded to the currency until the final amount |
| Exchange rates | Decimal string, six or more significant digits, with source and timestamp | Rates are inputs to rounding, not amounts |
| Statistics, forecasts, averages shown as estimates | Float acceptable | Never charged, paid or booked |
| Database column | `numeric(p, s)` or `bigint` plus `currency` column, `CHECK` on scale and `NaN` | PostgreSQL `money` has no currency and depends on `lc_monetary` |
| JSON field | Integer minor units with currency, or decimal string in major units; document which | JSON numbers beyond double precision are not interoperable (RFC 8259) |

## 2. Exponents (ISO 4217 list published 2026-09-17)

| Minor digits | Codes | Notes |
| --- | --- | --- |
| 0 | BIF, CLP, DJF, GNF, ISK, JPY, KMF, KRW, PYG, RWF, UGX, UYI, VND, VUV, XAF, XOF, XPF | `* 100` makes these 100 times too large |
| 2 | 139 other codes | The common case, not a universal rule |
| 3 | BHD, IQD, JOD, KWD, LYD, OMR, TND | `toFixed(2)` drops a digit |
| 4 | CLF, UYW | Units of account |
| none | XAG, XAU, XBA, XBB, XBC, XBD, XDR, XPD, XPT, XSU, XTS, XUA, XXX | Metals, special codes; not ordinary money |

Provider exceptions seen in Stripe's currency documentation: ISK and UGX
are zero-decimal in ISO but must be sent as two-decimal values ending in
`00`; HUF and TWD are charged with two decimals but treated as zero-decimal
for payouts (payout amounts divisible by 100); amounts have per-method
digit limits. Keep a per-provider table and test it.

## 3. Rounding modes on ties

| Value | Half-even | Half-up / away from zero | JS `Math.round` (ties to +infinity) |
| --- | --- | --- | --- |
| 0.125 to cents | 0.12 | 0.13 | n/a |
| 0.135 to cents | 0.14 | 0.14 | n/a |
| -0.125 to cents | -0.12 | -0.13 | n/a |
| 2.5 to integer | 2 | 3 | 3 |
| -2.5 to integer | -2 | -3 | -2 |

Defaults: Python `Decimal` context half-even (precision 28);
`Intl.NumberFormat` `halfExpand`; PostgreSQL `round(numeric)` away from
zero, `round(double precision)` to even on most machines; Java requires an
explicit `RoundingMode` for inexact `divide`; `setScale(int)` is a legacy overload that throws unless the rescale is exact.

## 4. Rounding point

Three lines of 0.99 with 19 % tax:

| Policy | Computation | Tax |
| --- | --- | --- |
| Per line, half-even | 3 x round(0.1881) | 0.57 |
| Per document, half-even | round(2.97 x 0.19 = 0.5643) | 0.56 |

Both can be lawful; the policy must be chosen by finance or the tax rule
(for UK VAT see HMRC VAT Notice 700, 17.5 and 17.6) and used everywhere the
amount appears. If lines must show tax and the document total must use the
per-document figure, allocate the document tax back over lines.

## 5. Allocation

Algorithm (largest remainder): compute each share as `total * ratio_i /
sum(ratios)` exactly, take the floor in minor units, then give the
remaining units one each to the shares with the largest fractional parts,
breaking ties by a stable key. Properties: shares sum to the total, each
share differs from its exact value by less than one unit, and the result
is deterministic.

| Total (minor units) | Ratios | Result |
| --- | --- | --- |
| 100 | 1 : 1 : 1 | 34, 33, 33 |
| 5 | 70 : 30 | 4, 1 |
| 1000 | seven equal | 143 x 6, 142 |
| 1000 discount over lines 1999, 2999, 499 | proportional to line amount | 364, 545, 91 |

Store the allocated results. Refund a line by reversing its stored share
of discount and tax; never recompute the split after some lines changed.
For negative totals allocate the magnitude and negate.

## 6. Language traps

| Language | Trap | Safe form |
| --- | --- | --- |
| JavaScript | `0.1 + 0.2`, `19.99 * 100 = 1998.9999999999998`, `(1.005).toFixed(2) = "1.00"`, `JSON.parse` above 2^53 | Integers or `BigInt`, decimal library, parse amounts from strings |
| JavaScript | `Number("1.234,56")` is `NaN`, `parseFloat` gives `1.234` | Locale-aware parse into a decimal string or canonical input |
| Python | `Decimal(0.1)` copies binary error; `round(2.675, 2) = 2.67` on floats | `Decimal("0.1")`, `quantize` with explicit rounding, trap `FloatOperation` (catches float constructors and ordering comparisons, not `==`) |
| Java | `new BigDecimal(0.1)`; `equals` compares scale (`2.0 != 2.00`); `divide` throws on non-terminating | `new BigDecimal("0.1")` or `valueOf`, `compareTo`, `stripTrailingZeros` or fixed `setScale` for keys, `divide(x, scale, mode)` |
| SQL | `float`/`real` columns, PostgreSQL `money`, `NaN` in `numeric`, ORM mapping `numeric` to float | `numeric(p, s)` or `bigint` with checks; verify driver type |
| Spreadsheets and CSV | Cells are binary floats; exports lose trailing zeros or apply locale separators | Export amounts as text in a fixed format with currency |

## 7. Test catalog

| Test | Cases |
| --- | --- |
| Sum-back property | Random totals and ratios, including zero, one share, negative totals |
| Refund property | Refunding all lines in any order sums exactly to the original charge; any subset sums to its stored allocations |
| Ties | 0.125, 0.135, -0.125, 2.5, -2.5 under the chosen mode |
| Float conversion | `19.99`, `4.35`, `1.005` from user or legacy float input |
| Exponents | One 0-digit, one 2-digit, one 3-digit currency, plus ISK or UGX at the provider boundary |
| Range | Values around 2^53 minor units and an 18-decimal token amount |
| Mixed currency | Adding or comparing different currencies fails |
| Conversion | Recorded rate reused for refunds; no inverse of a rounded rate |
| Reconciliation | Per-line versus per-document totals under the stored policy; ledger postings sum to zero per currency |

## Sources

- Martin Fowler, Money pattern (Patterns of Enterprise Application
  Architecture, chapter 18): currency with amount, lost pennies, allocation.
- ISO 4217 list one, SIX Group (published 2026-09-17): minor-unit digits.
- Stripe, Supported currencies: minor units, zero-decimal list, ISK, UGX,
  HUF and TWD special cases, digit limits.
- Python `decimal` documentation: context defaults, `quantize`,
  `from_float`, `FloatOperation`.
- Java SE `BigDecimal` documentation: double constructor, `valueOf`,
  `equals` versus `compareTo`, `divide` on non-terminating expansions.
- PostgreSQL wiki "Don't Do This" (money type) and numeric types
  documentation (tie rounding, `NaN` and infinity).
- MDN, `Intl.NumberFormat` (`roundingMode` default `halfExpand`,
  `roundingIncrement`), `Math.round`, `Number.prototype.toFixed`.
- RFC 8259, section 6: JSON number interoperability.
- HMRC VAT Notice 700, sections 17.5 and 17.6: VAT rounding on invoices.
- Council Regulation (EC) 1103/97: six-significant-figure conversion
  rates, no inverse rates.
- voidmatcha/frontend-niche-skills `money-and-precision-contracts`,
  sriptcollector/toolbay-skills `money-math-review` and dinerojs/skills
  `dinero-best-practices` SKILL.md files (float, rounding-order, allocation,
  currency and provider checks), distilled and cross-checked.
