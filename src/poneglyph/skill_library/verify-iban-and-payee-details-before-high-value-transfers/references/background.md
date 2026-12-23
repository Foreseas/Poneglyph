# Verify IBAN and recipient details before high-value transfers: background

## Notes
Even though IBANs have built-in Mod-97 check digits that catch accidental typos, check digits do **not** protect against a valid IBAN belonging to a fraudster.

## Result format
High-value bank transfer with full IBAN and payee verified out-of-band and any VoP mismatch or unavailable check resolved before authorization.

## Failure cases
- Sent funds to a scammer's IBAN: call your bank's **fraud hotline immediately** (minutes matter for recall requests), file a police report (Strafanzeige), and provide the reference to your bank.
- VoP shows 'Close Match' (e.g. GmbH vs. full name): verify the exact legal entity name with the payee before authorizing.

## Sources (checked 2026-12-23)
- Deutsche Bundesbank: Echtzeitüberweisung & Regulation (EU) 2024/886 (https://www.bundesbank.de/resource/blob/965830/0f3d6f33fa7659ba3f63d039ea3f83af/472B63F073F071307366337C94F8C870/faltblatt-echtzeitueberweisung-data.pdf#page=3 ; https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX%3A32024R0886#page=11)
- BSI / Polizei-Beratung: Schutz vor Rechnungsbetrug (Business Email Compromise / BEC) (https://www.polizei-beratung.de/)
