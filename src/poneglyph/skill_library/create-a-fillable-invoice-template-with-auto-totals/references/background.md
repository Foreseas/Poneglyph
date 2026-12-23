# Create a fillable invoice template with auto-totals: background

## Notes
Verify local statutory invoice requirements (for example, German UStG §14, EU VAT Directive 2006/112/EC, or UK HMRC VAT invoice rules) with an accountant if you charge VAT or apply small-business exemptions.

## Result format
A protected `.xltx`/`.ots` template file with verified formulas, 1-page print layout, and a sample exported PDF.

## Failure cases
- Line-item count exceeds the template's 15 rows—insert rows inside the middle of the `SUM(...)` range so the total formula expands automatically.
- Rounding discrepancy on mixed-rate invoices—verify whether your tax jurisdiction rounds VAT per rate group or per line item and test with a known multi-rate check (e.g., EUR 100 @ 0% + EUR 100 @ 19% = EUR 219.00).
- B2B client requires structured XML e-invoicing—export via compliant e-invoicing software rather than a spreadsheet PDF.

## Sources (checked 2026-12-23)
- Your Europe — VAT Invoicing Rules (Mandatory Invoice Fields & Rates): https://europa.eu/youreurope/business/taxation/vat/vat-invoicing/index_en.htm
- German UStG §14 Statutory Invoice Fields: https://www.gesetze-im-internet.de/ustg_1980/__14.html
- Microsoft Support Protect a Worksheet in Excel: https://support.microsoft.com/en-us/office/protect-a-worksheet-3179efdb-1285-4d49-a9c3-f4ca36276de6
