---
name: evaluate-home-solar-and-heat-pump-quotes
description: "use this when comparing installer proposals for residential rooftop solar PV (with or without battery) or air/ground-source heat pumps: normalizing total installed cost per kWp or kW, verifying heating-load and shading calculations, auditing inverter/warranty/grid-connection terms, checking subsidy sequencing and testing realistic payback math. Not for general home remodeling bids."
metadata:
  version: "1.0.2"
  status: "partial"
  basis: "EU JRC PVGIS; Verbraucherzentrale Photovoltaik Planung, Batteriespeicher & Wärmepumpe im Eigenheim (2026-03-25); Verbraucherzentrale Energieberatung Wärmepumpen-Angebote; Marktstammdatenregister Webhilfe; KfW 458 program page & Musterformulierung auflösende Bedingung"
  not-checked: "examples were not executed; DIN EN 12831 is paywalled; ~850-1,050 kWh/kWp yield range, 8%/yr hype example, LFP preference, 20-30% deposit / 10-20% retention, and EUR 2,500+ meter-cabinet estimate were not verified on the opened pages (use PVGIS and current local rules; note JRC PVGIS may show seasonal maintenance notices)"
  resources: "references/background.md"
  tags: "household, solar, heat-pump, energy, quotes, finance"
  example-task: "Compare three residential 10 kWp rooftop solar + 10 kWh battery proposals and flag inflated self-consumption or payback assumptions."
---
# Evaluate home solar and heat pump quotes

## When to use / not
- Use for comparing technical specifications, warranties, subsidies and payback math on home PV or heat-pump installer quotes.
- Not for general bathroom/kitchen renovation contractor bids (see plan-home-renovation-quotes).

## Steps
1. **Demand a proper site sizing basis**: for heat pumps, insist on a room-by-room heat-load calculation (DE: Heizlastberechnung nach DIN EN 12831) and radiator flow-temperature check (<55 °C year-round as a rule of thumb per Verbraucherzentrale) rather than guessing from old boiler wattage; for PV, confirm a stable, **asbestos-free** roof, orientation, tilt and shading simulation (e.g., EU JRC PVGIS).
2. **Normalize quotes to apples-to-apples metrics**: compare price per installed kWp (PV without battery), marginal price per kWh of usable battery capacity, and turnkey heat-pump cost including hydraulic balancing (hydraulischer Abgleich), electrical upgrades, concrete pad and old-system disposal.
3. **Audit equipment specs and warranties separately**: check panel product vs performance warranty, inverter brand/hybrid capability/warranty, battery cycle life and chemistry (avoid oversized batteries that cycle half-full to full and age faster per Verbraucherzentrale; LFP is commonly preferred for longevity/safety), and heat-pump seasonal efficiency (SCOP/JAZ) + noise rating (dB(A) at property line).
4. **Stress-test payback assumptions**: verify realistic annual yield (check PVGIS for your exact roof; ~850–1,050 kWh/kWp typical rule of thumb in Central Europe), honest electricity price inflation (not 8 %/yr hype), realistic self-consumption (Verbraucherzentrale cites **~20–30 %** without battery for a typical 4-person/5 kWp household; higher with a right-sized battery), battery standby losses, and current feed-in tariff rules (DE Solarspitzengesetz Feb 2025: no feed-in pay during negative exchange prices for new systems).
5. **Check hidden exclusions**: scaffolding, meter-cabinet upgrades (Zählerschrank), wall penetrations, utility grid connection/registration (Netzbetreiber) separately from mandatory **Marktstammdatenregister (MaStR)** registration (required for EEG feed-in pay; operator must complete/confirm), and electrical inspection fees.
6. **Verify subsidy application order BEFORE signing**: for German **KfW 458** heat-pump grants, first obtain a **Bestätigung zum Antrag (BzA)** from an energy-efficiency expert/specialist contractor, then sign a delivery/service contract containing the required **suspensive/resolutive condition (aufschiebende oder auflösende Bedingung)** tied to KfW approval (plus expected implementation date within the approval period) BEFORE submitting the KfW application — retroactively adding the condition later is not permitted (nicht zulässig, KfW 458).
7. **Tie payment milestones to physical progress**: avoid >20–30 % upfront deposits; keep the final 10–20 % until commissioning, documentation handover and grid registration are complete.

## Pitfalls
- Oversizing a home battery so it rarely cycles in winter (staying between half-full and full), accelerating aging and pushing payback past warranty life.
- Signing an unconditional heat-pump contract before obtaining the BzA and KfW 458 suspensive/resolutive clause, forfeiting subsidies.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
