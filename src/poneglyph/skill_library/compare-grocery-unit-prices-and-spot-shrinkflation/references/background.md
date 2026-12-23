# Calculate unit prices and spot shrinkflation while grocery shopping: background

## Notes
Comparing normalized unit prices and drained weights makes package downsizing and promotional traps immediately visible so you can pick the better value.

## Result format
Apples-to-apples unit-price comparisons (`price per kg / L / load / drained kg`) across competing packages.

## Failure cases
- Online store hides unit price or uses inconsistent units: calculate `price / net_grams * 1000` on your phone calculator in 5 seconds.
- Concentrated detergent looks pricier per liter than diluted detergent: always compare **cost per standard wash load**, never cost per liter.

## Sources (checked 2026-12-23)
- Preisangabenverordnung (PAngV) §§ 4–5 Grundpreisangabe (https://www.gesetze-im-internet.de/pangv_2022/__4.html ; https://www.gesetze-im-internet.de/pangv_2022/__5.html)
- NIST: Unit Pricing Guide for Consumers (https://www.nist.gov/pml/owm/unit-pricing)
