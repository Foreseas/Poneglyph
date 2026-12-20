# Verify product listings before recommending: background

## Notes
Most wrong recommendations come from variant mix-ups, not from wrong product choice. A short checklist right before sending catches them.

## Result format
The recommendation with link, variant details, stock status, seller, price and check time.

## Failure cases
- Variant not in stock: say so and offer the nearest alternative.
- Page shows conflicting data: trust the specification table and flag the conflict.
- Price changes after checking: state the check time.

## Sources (checked 2026-12-17)
- General operational and practitioner experience
- EU Omnibus Directive 2019/2161 on marketplace transparency (seller identity, ranking) (eur-lex.europa.eu)
