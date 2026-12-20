# Create faithful product visualizations: background

## Notes
Image models blend training data and tend to add brand marks and change colours. Fixing the product list first and checking item by item makes previews trustworthy. Several jurisdictions and platforms require labelling of AI-generated images in advertising contexts.

## Result format
Product list (item | brand/model | colour | link | photo), the image, and a check table (item | match | deviation | action).

## Failure cases
- Generator cannot hold an item: show the product photo instead of a generated version.
- Colour impossible to match: say so in the caption.
- No reference-image support: describe items in more detail and check harder.

## Sources (checked 2026-12-17)
- EU AI Act (Regulation (EU) 2024/1689) Art. 50 transparency obligations for synthetic content (eur-lex.europa.eu)
- General operational and practitioner experience
