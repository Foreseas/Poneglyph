# Reconcile multi-currency expense sheets for reimbursement: background

## Notes
ISO 4217 three-letter codes prevent ambiguity between dollar or franc currencies (USD vs CAD vs AUD). Always store raw receipt currency amounts alongside converted totals so policy audits can re-run rates if required.

## Result format
Spreadsheet with columns: Row ID, Date, Vendor, Category, Payment Method, Original Currency, Original Amount, FX Rate, Rate Source, Base Amount, Card FX Fee, Total Reimbursable, Receipt File.

## Failure cases
- Card statement posts two days after the receipt date—match by merchant name and original foreign amount, then cite the settlement date.
- Cash exchanged at an airport kiosk at a worse rate than mid-market—check whether your reimbursement policy allows using the exchange receipt's actual effective rate, and attach the receipt as proof.
- Partial personal items on a hotel folio—subtract personal line items in the original currency before multiplying by the FX rate.

## Sources (checked 2026-12-23)
- ISO 4217 Currency Codes Standard: https://www.iso.org/iso-4217-currency-codes.html
- European Central Bank Euro Foreign Exchange Reference Rates: https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html
- IRS Publication 463 Travel, Gift, and Car Expenses (Recordkeeping): https://www.irs.gov/publications/p463
