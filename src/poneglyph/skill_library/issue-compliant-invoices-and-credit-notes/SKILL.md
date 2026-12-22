---
name: issue-compliant-invoices-and-credit-notes
description: "use this when drafting legally compliant B2B or B2C invoices, small-amount receipts, reverse-charge cross-border invoices or corrective credit notes (Stornorechnung / Korrekturrechnung): verifying mandatory statutory fields (explicitly labelled for DE/EU § 14 UStG vs general), sequential numbering, VAT/exemption notices and e-invoicing formats. Not for chasing overdue payments."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "finance, invoicing, vat, small-business, compliance, billing"
  example-task: "Create an invoice template and mandatory-field checklist for a German Kleinunternehmer billing both domestic and EU business clients."
---
# Issue compliant invoices and credit notes

## When to use / not
- Use for creating compliant invoices and properly correcting invoice errors with credit notes.
- Not for chasing unpaid overdue invoices (see manage-unpaid-invoices-and-reminders).

## Steps
1. **Include every mandatory statutory field** (DE/EU § 14 Abs. 4 UStG; check local law elsewhere): full legal name and address of seller and buyer, seller's tax number (Steuernummer) or VAT ID (USt-IdNr.), invoice date, unique sequential invoice number, delivery/service date (Leistungsdatum), clear itemized description + quantity + unit price, net amount, tax rate + tax amount (or statutory exemption note) and gross total.
2. **Add the exact statutory VAT note when applicable**: for German small-business exemption (§ 19 UStG), state the statutory exemption notice (e.g. 'Gemäß § 19 UStG wird keine Umsatzsteuer berechnet') and omit any VAT rate/amount (do NOT print '0 % VAT'); for EU B2B cross-border services, include both VAT IDs (verify via EU VIES) and the `Reverse Charge / Steuerschuldnerschaft des Leistungsempfängers` notice.
3. **Check simplified small-invoice rules**: in Germany, invoices up to €250 gross (§ 33 UStDV) may omit buyer address and invoice number, though keeping full fields is cleaner.
4. **Separate e-invoice receipt from issuance mandates**: in Germany, domestic B2B businesses must already be able to **receive** structured EN 16931 e-invoices (XRechnung / ZUGFeRD) since 2025, while mandatory **issuance** phases in later with statutory transitional rules and exemptions (e.g. small-value/§ 19 rules—verify current § 14 UStG).
5. **State clear payment terms**: include IBAN/BIC, payment reference (invoice number), exact due date (`due by 2026-12-31` rather than vague 'payable immediately') and any agreed early-payment discount (Skonto).
6. **Never silently overwrite or delete an issued invoice**: if an error occurs after sending, issue a formal **cancellation/credit note (Stornorechnung)** with its own sequential number referencing the original invoice number and date, then issue a corrected invoice.
7. **Archive the exact sent PDF/XML immutably** alongside proof of delivery.

## Pitfalls
- Showing VAT on an invoice while claiming Kleinunternehmer exemption — under DE § 14c UStG, erroneously invoiced VAT must still be paid to the tax office.
- Omitting the service/delivery date (Leistungsdatum), which can invalidate a business client's input-VAT deduction.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
