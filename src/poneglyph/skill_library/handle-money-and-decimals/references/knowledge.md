# Money and decimals: background knowledge

Binary floating point cannot represent most decimal fractions. `0.1 + 0.2`
is `0.30000000000000004` and `1.1 * 3` is `3.3000000000000003`; in
JavaScript `19.99 * 100` is `1998.9999999999998`, so converting to cents
with `Math.floor`, `| 0`, `parseInt` or an integer cast silently charges
1998. Errors are small per step but they compound over sums, they make
equality checks fail, and they flip rounding at exact ties: `(1.005)
.toFixed(2)` is `"1.00"` and Python's `round(2.675, 2)` is `2.67`, because
the stored binary values sit just below the tie. The fix is a
representation, not a rounding trick: integer counts of a fixed minor unit,
or a decimal type that stores an integer coefficient plus a base-ten scale.
Floats are acceptable only for statistics and estimates that never become
an amount someone is charged, paid or shown as owed.

Decimal types are exact only if values enter them exactly. Constructing a
decimal from a float copies the binary error: Python's `Decimal(0.1)` and
Java's `new BigDecimal(0.1)` both equal
`0.1000000000000000055511151231257827021181583404541015625`. Construct from
strings or integers; Java's `BigDecimal.valueOf(double)` goes through the
shortest decimal string, and Python can trap `FloatOperation`: float constructors and ordering
comparisons then raise, while `==` and `Decimal.from_float` stay silent, so review those by hand. Division is where
exactness ends: Java's `divide` without a scale or `MathContext` throws
`ArithmeticException` on a non-terminating result such as one third, and
Python's default context silently rounds to 28 significant digits with
`ROUND_HALF_EVEN`. Equality differs by language too: Java's
`BigDecimal.equals` compares value and scale, so `2.0` and `2.00` are
unequal and become different keys in a `HashMap`, while `compareTo` and
Python's `==` compare value only. Normalise scale before using decimals as
keys or comparing serialised forms.

Integer minor units are simple and fast but have two limits. The exponent
is not always 2: the ISO 4217 list (SIX, published 2026-09-17) gives 0
minor digits for 17 codes including JPY, KRW, VND, CLP, ISK and UGX, 3 for
BHD, IQD, JOD, KWD, LYD, OMR and TND, 4 for the units of account CLF and
UYW, and none for metals and special codes such as XAU and XDR. Hard-coded
`* 100`, `/ 100` or `toFixed(2)` is wrong for every non-2 currency. And
the range is finite: JavaScript numbers are exact integers only up to
2^53 - 1 (`9007199254740991`), `JSON.parse` silently rounds
`9007199254740993` to `...992`, and token amounts with 18 decimals pass
that limit beyond about 0.009007 of a token. Use 64-bit integers, `BigInt` or a
bigint-backed money library for large values and crypto, and send such
amounts over JSON as strings; RFC 8259 notes that only IEEE double
precision can be assumed interoperable for JSON numbers.

A provider's exponent is a separate fact from ISO's. Stripe expects
amounts in the currency's minor unit (`1099` is 10.99 USD, `500` is 500
JPY) but requires ISK and UGX, which ISO lists with 0 digits, to be sent
as two-decimal values ending in `00`, and treats HUF and TWD as
zero-decimal for payouts while charging them with two decimals; it also
caps the number of digits per amount. Other providers send decimal strings
in major units. Every boundary needs an explicit conversion table per
provider, not the ISO exponent and not the internal one.

Rounding has two independent choices: the mode and the point. Modes
disagree on ties: JavaScript's `Math.round` rounds ties toward plus
infinity (`Math.round(-2.5)` is `-2`), `Intl.NumberFormat` rounds ties
away from zero by default (`halfExpand`), Python's `Decimal` defaults to
half-even, and PostgreSQL rounds `numeric` ties away from zero while
`double precision` rounds them to even. Half-even avoids systematic bias
over many operations; half-up is common on consumer documents; tax law
sometimes prescribes rounding down or a consistent method. The rounding
point matters more: rounding tax per unit, per line or once per document
gives different totals, and both can be legal. HMRC's VAT Notice 700
(section 17.5), for example, lets invoice traders round the total VAT on
an invoice down to a whole penny, and allows line-level VAT rounded down to
0.1p or to the nearest 1p or 0.5p, provided the method is consistent;
for retailers HMRC's manual says the round-down concession is generally not
appropriate: they use a retail scheme or round to the nearest 1p (VATREC12020). Whatever is chosen must be
identical in every code path that computes the same number, or invoices,
receipts, refunds and reports disagree.

Rounding loses or creates value unless something absorbs the difference.
Splitting 100 cents three ways by rounding each share gives 33 + 33 + 33 =
99. Fowler's Money pattern (PoEAA) puts currency next to amount, refuses
to add different currencies, and replaces division with allocation: divide
by ratios in integer minor units, then hand out the remainder one unit at a
time by a deterministic rule (largest fractional remainder first, then a
stable tie-break such as party ID), so the parts always sum to the whole.
Weights must be nonnegative with a positive sum; compute `total * weight`
in a wider integer type and compare integer remainders, never floats.
The same mechanism applies to order discounts spread over lines,
instalments, proration, revenue shares, tax spread over lines and refunds
of bundled items. Allocation must be computed once and stored: recomputing
it later with different inputs (one line already refunded, a changed
ratio) produces a different remainder distribution and a cent of drift.

Currency conversion is a multiplication by a rate that must itself be
exact and recorded. Rates are decimals with more precision than either
currency (six or more significant digits); converting introduces a
rounding into the target exponent, so convert each amount once, store
both the source amount and the converted amount with the rate, its source
and its timestamp, and never convert back with an inverse of a rounded
rate. The euro changeover regulation (EC 1103/97) fixed conversion rates
to six significant figures and forbade rounded inverse rates for exactly
this reason. Summing converted amounts and converting a sum give different
results; the reporting rule must say which one is authoritative.

Storage types repeat the same traps. PostgreSQL's `money` type stores no
currency and reads amounts according to the database's `lc_monetary`
setting, so changing that setting changes the meaning of every stored
value, and it cannot hold fractions of a cent; the PostgreSQL wiki
recommends `numeric` (optionally with a currency column) or integers.
`numeric` accepts `NaN`, and unconstrained `numeric` accepts infinities;
constrain precision and scale and add checks. PostgreSQL rounds excess
fractional digits to the column scale before a `CHECK` sees the value, so
validate incoming precision before it reaches the database. `float`, `double`, `real`
and spreadsheet cells are inexact. ORMs and drivers frequently map
`numeric` to a float by default; check the mapped type, not the column.

Display and parsing are edge concerns with their own rules. Format with
`Intl.NumberFormat` or the platform's locale formatter from the exact
value, at the last step; formatting is also rounding (`Intl` rounds
1234.5 JPY to `¥1,235` with its default mode). Locale input such as
`"1.234,56"` is `NaN` to `Number` and `1.234` to `parseFloat`; parse with
locale-derived separators into a decimal string, or restrict input to one
canonical format. Cash payments may require rounding to an increment
larger than the minor unit (for example 0.05 in Swiss francs); that is a
separate, explicit step at payment time with its own ledger line, not a
change to the price.

A ledger makes money errors visible instead of silent. Every movement is
a transaction of postings in one currency that sum to zero; balances are
derived from postings; corrections are new reversing postings, never edits
of old amounts; and a reconciliation compares internal totals with the
provider's settlement reports per currency. A rounding residue that
belongs nowhere (FX gains, cash rounding, allocation remainders) gets its
own account so the ledger still balances.
