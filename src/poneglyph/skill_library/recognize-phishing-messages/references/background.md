# Recognize phishing messages: background

## Notes
National agencies publish current scam patterns: BSI and the Verbraucherzentrale Phishing-Radar in Germany, NCSC in the UK (phishing reporting service), FTC in the US.

## Result format
A verdict (likely phishing / likely real / unsure) with the signs found, the safe verification step, and an action list if anything was clicked or paid.

## Failure cases
- Unsure: treat as phishing and verify via the official channel.
- Account already taken over: follow the provider's recovery process immediately.
- Money transferred: banks can sometimes recall payments only if contacted very fast.

## Sources (checked 2026-12-17)
- BSI, Phishing erkennen (bsi.bund.de)
- Verbraucherzentrale NRW, Phishing-Radar (verbraucherzentrale.de)
- FTC, how to recognize and avoid phishing scams (consumer.ftc.gov)
