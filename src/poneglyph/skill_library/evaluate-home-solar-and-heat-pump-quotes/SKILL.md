---
name: evaluate-home-solar-and-heat-pump-quotes
description: "use this when comparing installer proposals for residential rooftop solar PV (with or without battery) or air/ground-source heat pumps: normalizing total installed cost per kWp or kW, verifying heating-load and shading calculations, auditing inverter/warranty/grid-connection terms, checking subsidy sequencing and testing realistic payback math. Not for general home remodeling bids."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "household, solar, heat-pump, energy, quotes, finance"
  example-task: "Compare three residential 10 kWp rooftop solar + 10 kWh battery proposals and flag inflated self-consumption or payback assumptions."
---
# Evaluate home solar and heat pump quotes

## When to use / not
- Use for comparing technical specifications, warranties, subsidies and payback math on home PV or heat-pump installer quotes.
- Not for general bathroom/kitchen renovation contractor bids (see plan-home-renovation-quotes).

## Steps
1. **Demand a proper site sizing basis**: for heat pumps, insist on a room-by-room heat-load calculation (DE: Heizlastberechnung nach DIN EN 12831) and radiator flow-temperature check (≤55 °C ideal) rather than guessing from old boiler wattage; for PV, insist on roof orientation, tilt and shading simulation (e.g. PVGIS).
2. **Normalize quotes to apples-to-apples metrics**: compare price per installed kWp (PV without battery), marginal price per kWh of usable battery capacity, and turnkey heat-pump cost including hydraulic balancing, electrical upgrades, concrete pad and old-system disposal.
3. **Audit equipment specs and warranties separately**: check panel product vs performance warranty, inverter brand/hybrid capability/warranty, battery cycle life and chemistry (LFP preferred for home safety/longevity), and heat-pump seasonal efficiency (SCOP/JAZ) + noise rating (dB(A) at property line).
4. **Stress-test payback assumptions**: verify realistic annual yield (~850–1,050 kWh/kWp in Central Europe), honest electricity price inflation (not 8 %/yr hype), actual self-consumption ratio (often 25–40 % without battery, 55–75 % with right-sized battery) and feed-in tariff.
5. **Check hidden exclusions**: scaffolding, meter-cabinet upgrades (Zählerschrank), wall penetrations, utility grid connection/registration (Netzbetreiber) separately from mandatory **Marktstammdatenregister (MaStR)** registration (which the system operator must complete/confirm), and electrical inspection fees.
6. **Verify subsidy application order BEFORE signing**: for German **KfW 458** heat-pump grants, you must first sign a delivery/service contract containing the required **suspensive/resolutive condition (aufschiebende oder auflösende Bedingung)** tied to grant approval before submitting the KfW application.
7. **Tie payment milestones to physical progress**: avoid >20–30 % upfront deposits; keep the final 10–20 % until commissioning, documentation handover and grid registration are complete.

## Pitfalls
- Oversizing a home battery so it rarely cycles in winter, pushing battery payback past its warranty life.
- Signing an unconditional heat-pump contract before checking grant eligibility rules, forfeiting thousands in subsidies.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
