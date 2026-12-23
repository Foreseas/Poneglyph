# Write a polite overdue payment reminder sequence: background

## Notes
Under EU Directive 2011/7/EU (and national transpositions like German BGB §288), B2B creditors are generally entitled to statutory default interest and a flat EUR 40 recovery fee after default. Verify local rules before adding fees to an invoice.

## Result format
Three ready-to-send email templates (Day +3, Day +14, Day +30) plus an accounts-receivable tracking log.

## Failure cases
- Client says they never received the invoice—resend the EXACT same original invoice copy first (issue a corrected invoice with PO only if a formal amendment is genuinely needed) and confirm the next payment run date.
- Client admits cash-flow trouble—offer a short written 2-part installment schedule rather than letting silence drag on.
- No response after Day +30 final notice—suspend deliverables ONLY where backed by an established contractual or statutory right of retention, and consult local statutory dunning or legal counsel.

## Sources (checked 2026-12-23)
- EUR-Lex EU Late Payment Directive 2011/7/EU: https://eur-lex.europa.eu/eli/dir/2011/7/oj
- German Civil Code BGB § 286 (Default / Verzug) & § 288 (Default Interest): https://www.gesetze-im-internet.de/bgb/__286.html and https://www.gesetze-im-internet.de/bgb/__288.html
- UK GOV.UK Late Commercial Payments Guidance: https://www.gov.uk/late-commercial-payments-interest-debt-recovery
