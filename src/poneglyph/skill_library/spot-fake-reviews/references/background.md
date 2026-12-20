# Spot fake reviews: background

## Notes
The EU Omnibus Directive (EU) 2019/2161 requires traders to say whether and how they check that reviews come from real customers and bans fake reviews. The US FTC rule on consumer reviews and testimonials (16 CFR Part 465, effective October 2024) bans fake and incentivised-for-sentiment reviews.

## Result format
A short assessment: warning signs found (with examples), independent sources checked, trust level (high/medium/low), recommendation.

## Failure cases
- Few reviews: treat the rating as uninformative.
- Language barrier: machine-translate a sample and look at structure, not style.
- Suspected fraud: report via the platform's tools.

## Sources (checked 2026-12-17)
- Directive (EU) 2019/2161 (Omnibus), Annex I point 23b–23c (eur-lex.europa.eu)
- FTC, Trade Regulation Rule on the Use of Consumer Reviews and Testimonials, 16 CFR Part 465 (ftc.gov)
