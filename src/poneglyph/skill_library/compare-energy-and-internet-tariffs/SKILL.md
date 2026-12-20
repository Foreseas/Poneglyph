---
name: compare-energy-and-internet-tariffs
description: "use this when reviewing or switching a household metered energy (electricity, gas) or flat-rate home internet tariff: gathering real annual usage or required bandwidth and current contract end dates, calculating true average monthly cost over the full minimum term (including base fee, unit rate, setup fees and bonuses), checking price guarantees and renewal terms, and timing the switch cleanly without gaps. Not for mobile phone plans or cancelling contracts alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "household, tariffs, utilities, internet, switching, personal-finance"
  example-task: "Compare three 24-month electricity tariffs with different base fees, kWh rates and first-year bonuses."
---

# Compare energy and internet tariffs

## Steps
1. **Gather your real baseline**: last 12 months' actual consumption (kWh for electricity/gas; realistic speed needed for internet), current monthly cost, current contract end date and notice period.
2. **Calculate true cost over the minimum term** (usually 12 or 24 months):
   - **Metered energy (electricity/gas)**: `Total = (base fee × months) + (unit price × annual kWh × years) + setup fees − guaranteed bonuses`.
   - **Flat-rate home internet**: `Total = (monthly fee × months) + activation/shipping/router rental fees − guaranteed credits` (account for introductory months at a lower rate).
   Then divide by months for the real monthly average, and calculate **year 2 without bonuses** so you know when to switch again.
3. **Check tariff terms carefully**:
   - **Price guarantee** (full vs limited — does it cover taxes/grid fees?);
   - **Bonus traps**: some bonuses pay out only after 12 full months and vanish if you move or switch early;
   - **Minimum term & renewal**: in Germany, consumer contracts since March 2022 renew indefinitely with max 1-month notice after the initial term (§ 309 No. 9 BGB);
   - **Internet**: check real available speed at your exact address (DSL/cable/fibre), upload speed, router rental vs own router, activation fees.
4. **Check provider reliability**: avoid prepay-only (Vorkasse) or kWh-package tariffs (where unused kWh are forfeited and overages are steep); check independent ratings/complaint history.
5. **Switch cleanly**: for electricity/gas, the new provider normally handles cancellation for you (except special termination after a price hike, which you send yourself in writing); record meter readings on switch day.
6. **Set a calendar reminder** 6 weeks before the price guarantee or initial term ends.

## Pitfalls
- Sorting comparison portals by "first-year price with bonus" and getting hit by a huge year-2 jump.
- Comparison sites hiding tariffs that do not pay commission — check local municipal utilities (Grundversorger/Stadtwerke) too.

## Output
Tariff comparison table (provider | base fee | unit rate | bonuses | year-1 total | year-2 total | guarantee | notice) and switch checklist.

## Common failure cases
- Price increase notice received: check special termination right (Sonderkündigungsrecht) and send cancellation directly before the deadline.
- Moving house: check whether the contract moves with you or grants a special exit right.

See `references/background.md` for background notes, example prompt, and sources.
