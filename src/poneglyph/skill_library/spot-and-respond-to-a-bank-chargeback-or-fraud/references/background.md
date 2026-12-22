# Spot and respond to a bank chargeback or fraud: background

## Notes
Fast reporting strengthens liability protection under payment laws (e.g. PSD2 / Regulation E), while written evidence wins merchant disputes.

## Result format
Incident log (tx ID, amount, merchant, timestamps), containment steps, merchant emails, bank case reference and follow-up date.

## Failure cases
- Bank rejects an unauthorized-fraud claim alleging "gross negligence": request the full technical log/evidence they relied on and escalate to the financial ombudsman/regulator.
- Repeated small test charges ($0–$2) appear: treat as active card probing—freeze and reissue immediately.

## Sources (checked 2026-12-22)
- European Consumer Centre (ECC) chargeback and card dispute guide (eccnet.eu)
- FTC & CFPB guidance on unauthorized electronic transfers and billing disputes (ftc.gov, consumerfinance.gov)
- Primary guidance reference: https://www.gesetze-im-internet.de/bgb/__676b.html
