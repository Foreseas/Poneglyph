---
name: verify-product-listings-before-recommending
description: "use this when you recommend or link a specific product from an online shop or marketplace and need to be sure it is exactly the right one: brand and model from the detail data rather than the title, the right variant (size, colour, connectivity, region), stock on the exact page, seller, and price at check time. Not for comparing several products."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "shopping, product-listing, variant-check, recommendation, marketplace, verification"
  example-task: "Before sending a link to a smart kitchen scale with app support, verify it is the app variant in stock."
---
# Verify product listings before recommending

## When to use / not
- Use right before sending a link or a buy recommendation.
- Not for choosing between models (see compare-products-before-buying) or assessing reviews (spot-fake-reviews).

## Checklist
1. **Brand and model** from the specification or detail section, not only from the title; marketplace titles are often keyword-stuffed.
2. **Variant**: size, colour, capacity, connectivity (e.g. app/Bluetooth version vs basic), plug type, region version, model year. Variants share one page — check which is selected in the link.
3. **Colour & conflicting variant data**: verify colour on the product photo and colour code/article number, not just the colour name; if title, photo and spec sheet conflict on the variant, withhold any exact-match claim and flag the mismatch.
4. **Availability**: the needed size or variant is in stock on exactly the linked page; report immediately if not.
5. **Seller and fulfilment**: who sells (brand, retailer, third party), shipping country, return policy.
6. **Price** at check time incl. shipping; note the time.
7. **Clean and re-verify link**: remove tracking parameters, then reopen the cleaned URL to confirm it still resolves to the exact variant and in-stock offer before sharing.
8. **One-line proof** in the recommendation: "checked 14:20, size M in stock, sold by …".

## Pitfalls
- Recommending from a search result card; cards often show another variant's price or photo.
- Same model number with different specs in other regions.
- Affiliate or sponsored placements ranked above the matching product.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
