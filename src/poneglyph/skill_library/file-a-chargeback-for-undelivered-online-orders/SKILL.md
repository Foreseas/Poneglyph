---
name: file-a-chargeback-for-undelivered-online-orders
description: "use this when a merchant fails to deliver a paid online order or refuses a refund after non-delivery and you need to file a credit or debit card dispute. Not for wire transfers, cash payments, or legal claims exceeding card-network rules."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited CFPB/FTC card-dispute guides on 2026-12-23"
  resources: "references/background.md"
  tags: "consumer, chargeback, banking, disputes, ecommerce"
  example-task: "Prepare the evidence packet and timeline to file a Visa or Mastercard chargeback for an online order that never arrived."
---
# File a chargeback for undelivered online orders

## When to use / not
- An online merchant missed the promised delivery date, stopped responding, or refused a refund after a lost shipment.
- Not for bank transfers (SEPA credit transfer), cryptocurrency payments, or disputes where the merchant is actively issuing a refund.

## Steps
1. Identify the earliest applicable dispute deadline FIRST (never let a statutory or issuer deadline expire while waiting on merchant or wallet replies), and contact the merchant in writing stating the order number, missed delivery date, and a short firm deadline.
2. Follow the exact rules for your card and jurisdiction: for US credit cards under the Fair Credit Billing Act, send a written billing-error notice to the issuer's billing-inquiries address within 60 days of the statement date; verify your card network's exact chargeback window (e.g., documented Visa/Mastercard scheme timelines such as 120 days from expected delivery / 540 days from transaction where applicable).
3. Assemble a concise evidence packet: order confirmation, itemized receipt, promised delivery date, carrier tracking showing non-delivery, and all written merchant correspondence.
4. Submit the dispute through your card issuer's portal or dispute form under the non-delivery / merchandise-not-received reason code.
5. Note the case reference number, keep copies of every uploaded document, and monitor whether a provisional credit is issued.
6. Respond promptly if the merchant submits representment evidence (for example, an invalid tracking number or delivery to a different address).

## Pitfalls
- Waiting past the 120-day card-network window while accepting repeated vague merchant promises.
- Filing a fraud dispute instead of a goods-not-received dispute when you authorized the purchase—wrong reason codes get rejected.
- Sending screenshots without timestamps, order numbers, or merchant contact details.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
