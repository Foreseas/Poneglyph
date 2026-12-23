---
name: create-a-fillable-invoice-template-with-auto-totals
description: "use this when building a reusable spreadsheet invoice template (Excel, LibreOffice Calc, or Google Sheets) with automatic line totals, tax calculation, and clean PDF export. Not for automated ERP e-invoicing or country-specific XML compliance engines."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, spreadsheets, invoicing, templates, small-business"
  example-task: "Build a clean LibreOffice Calc or Excel invoice template with auto-calculated line totals, VAT/tax, and locked formula cells."
---
# Create a fillable invoice template with auto-totals

## When to use / not
- Setting up a repeatable, error-free invoice template for freelance or small-business billing before exporting each invoice to PDF.
- Jurisdictions or B2B mandates requiring structured e-invoices (such as EN 16931 / XRechnung / ZUGFeRD XML) where dedicated invoicing software is required.

## Steps
1. Include every legally required header field for your jurisdiction: your business name, address, tax/VAT ID, client details, unique sequential invoice number, invoice date, service/delivery date, and payment due date.
2. Create a structured line-item table with columns: Description, Quantity, Unit Price, Tax Rate (if applicable), and Line Total.
3. Use defensive formulas that evaluate each row's tax rate in column D: `=IF(COUNTA(B15:C15)=2, ROUND(B15*C15, 2), "")` for line net in E15, net subtotal `=SUM(E15:E29)`, per-rate tax totals via `=ROUND(SUMIF(D15:D29, rate, E15:E29) * rate, 2)` for each applicable tax rate (e.g., 0% and 19%), and gross total `=NetSubtotal + SUM(TaxTotals)` (verify with a test case: EUR 100 at 0% + EUR 100 at 19% = EUR 219.00 gross).
4. Format currency cells consistently, configure Print Area to fit 1 page wide, and add payment details (IBAN/BIC or bank details and payment terms) in the footer.
5. Unlock only the data-entry cells, protect the worksheet to prevent accidental formula overwrites, and save the master file as a read-only template (`.xltx` or `.ots`).
6. Test with a dummy invoice containing fractional quantities and zero-tax items, verify rounding, and export to PDF to check page breaks.

## Pitfalls
- Omitting `ROUND(..., 2)` on line items, which causes visible penny discrepancies between displayed lines and the summed total.
- Overwriting the master template with client data instead of saving a new numbered copy per invoice.
- Assuming a plain PDF satisfies mandatory structured e-invoice laws where B2B XML formats apply.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
