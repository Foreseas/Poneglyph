---
name: verify-iban-and-payee-details-before-high-value-transfers
description: "use this when sending a large irreversible bank transfer (e.g. apartment deposit, car purchase, contractor invoice, notary escrow) and needing to verify IBAN/recipient match, defeat invoice-hijacking email scams via out-of-band callbacks, and use Verification of Payee (VoP). Not for reversible card payments."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "finance, banking, security, sepa, fraud-prevention, payments"
  example-task: "You received a €12,000 PDF invoice by email with 'updated bank details'; verify the IBAN safely before sending an irreversible SEPA transfer."
---
# Verify IBAN and recipient details before high-value transfers

## When to use / not
- Use before executing any large or first-time SEPA credit transfer, SEPA Instant payment, or international wire (which cannot be unilaterally reversed once settled).
- Not for small recurring bills or credit-card/PayPal purchases with buyer protection.

## Steps
1. **Treat any emailed 'updated bank details' notice as high-risk fraud (BEC / invoice hijacking)** until independently verified — attackers routinely compromise email threads and swap PDF IBANs.
2. **Verify out-of-band:** call the recipient (notary, landlord, contractor, car dealer) using a **phone number looked up independently** (official website, signed contract, or public registry—**never** the number printed inside the email/PDF) and confirm the **full IBAN and exact payee name** aloud.
3. **Check IBAN structure & Verification of Payee (VoP):** paste or type the IBAN carefully, and for **euro SEPA credit transfers** where EU **Verification of Payee** applies (Regulation (EU) 2024/886—availability depends on transfer type and jurisdiction), **stop and resolve any mismatch, close match, or unavailable check** out-of-band before authorizing payment.
4. If you send a small test transfer first, remember that a **small successful payment only checks routing—it does NOT prove the recipient's identity or guarantee recovery** of the main transfer if the account belongs to a fraudster; independent out-of-band verification remains mandatory.
5. Double-check the **payment reference (Verwendungszweck)** (exact invoice/file number), confirm the currency and fee option (SHA/OUR for SWIFT), and save the signed transfer confirmation PDF.

## Pitfalls
- Assuming a bank can 'pull back' an authorized SEPA credit transfer (standard or instant) or that a €1 test transfer proves payee legitimacy—once credited, recovery is never guaranteed.
- Clicking past a bank's Verification of Payee 'No Match' warning because the scammer told you to use a 'holding company' account.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
