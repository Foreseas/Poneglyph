---
name: price-handmade-craft-goods-using-materials-labor-and-overhead
description: "use this when calculating sustainable wholesale and retail prices for handmade or small-batch physical goods so you do not undercharge for labor, fees, and packaging. Not for enterprise SaaS pricing or regulated commodities."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited craft-pricing formulas on 2026-12-23"
  resources: "references/background.md"
  tags: "business, crafts, pricing, ecommerce, small-business"
  example-task: "Calculate sustainable Etsy and craft-market retail prices for hand-thrown ceramic mugs including kiln electricity and shipping."
---
# Price handmade craft goods using materials, labor, and overhead

## When to use / not
- You make physical handmade products and need a repeatable unit-economics formula covering materials, time, overhead, and platform fees.
- Not when you are pricing high-volume manufactured imports or software subscriptions.

## Steps
1. Calculate direct material cost per unit: raw materials, consumables (glue, glaze, thread), packaging/labels, and average waste/spoilage percentage (typically 5–15%).
2. Time a full batch from setup to cleanup and multiply hours per unit by a real target hourly wage (never $0—even if you are the sole maker).
3. Add allocated overhead per unit: studio utilities, equipment depreciation/maintenance, insurance, website/market booth fees divided by expected monthly units.
4. Separate markup from profit margin: calculate unit cost = Materials + (Labor_minutes / 60 x hourly_rate) + Overhead/unit, then solve for direct retail price using `Price = (UnitCost + FixedSellingFee) / (1 - FeeRate - TargetProfitMargin)` (requiring `1 - FeeRate - TargetProfitMargin > 0`), and check wholesale viability separately (commonly ~50% of retail).
5. Sanity-check against comparable artisan listings: if market price is below your sustainable floor, improve batch efficiency, bundle items, or move upmarket rather than selling at a loss.

## Pitfalls
- Pricing at '2x material cost' while ignoring 4 hours of skilled labor, effectively paying yourself pennies per hour.
- Forgetting marketplace fees (listing, transaction, offsite ads, payment processing) and 'free shipping' postage costs.
- Setting retail so low that you can never offer wholesale (50% off retail) to boutiques without losing money.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
