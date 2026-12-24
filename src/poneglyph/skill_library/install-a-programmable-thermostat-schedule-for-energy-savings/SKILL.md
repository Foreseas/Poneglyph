---
name: install-a-programmable-thermostat-schedule-for-energy-savings
description: "use this when programming weekday and weekend heating or cooling setbacks on an existing digital or smart thermostat to cut HVAC energy bills without sacrificing comfort or triggering heat-pump auxiliary-heat penalties. Not for high-voltage thermostat wiring."
metadata:
  version: "1.0.3"
  status: "partial"
  basis: "ENERGY STAR Smart Thermostats & FAQ; ENERGY STAR Programmable Thermostat At-A-Glance PDF; UBA Schimmelleitfaden (2024, Ch. 4.4, PDF p. 89 / printed p. 87)"
  not-checked: "examples were not executed; energy.gov/energysaver/thermostats returned 404 when checked so its 10%/7-10 F claim was removed; exact heat-pump 1-2 C setback range, 19-20 C / 24-25.5 C baselines, 30-60 min adaptive recovery, and 4-8 h underfloor thermal lag reflect general HVAC practice"
  resources: "references/background.md"
  tags: "household, energy-saving, thermostat, hvac, heating"
  example-task: "Set up an energy-saving weekday/weekend setback schedule on a home thermostat without causing heat-pump aux-heat spikes."
---
# Install a programmable thermostat schedule for energy savings

## When to use / not
- Optimizing an already-installed programmable or smart thermostat for winter heating or summer cooling efficiency.
- Not for wiring line-voltage (120V/240V) baseboard thermostats or modifying boiler control circuits (call a licensed HVAC technician or electrician).

## Steps
1. Identify your heating system type and thermal response first: check how fast your home recovers before setting deep setbacks—gas/oil furnaces handle deeper setbacks well, whereas air-source HEAT PUMPS with electric auxiliary strips or high-mass hydronic underfloor loops should use smaller **1–2 °C (2–4 °F)** setbacks or adaptive recovery.
2. Set at least **four daily periods** for weekdays (Wake, Away, Home, Sleep) and a separate weekend schedule matching actual occupancy.
3. Winter heating baseline: set occupied living areas around **19–20 °C (66–68 °F)**, and set back (ENERGY STAR suggests **~8 °F / ~4.4 °C lower** when asleep or away for standard systems) if your system recovers cleanly—monitor indoor humidity and cold exterior-wall surfaces rather than relying on a single minimum air temperature alone to prevent condensation and mold.
4. Summer cooling baseline: set occupied cooling around **24–25.5 °C (76–78 °F)**; ENERGY STAR suggests **7 °F (~4 °C) higher while away** and **4 °F (~2 °C) higher while asleep**.
5. Enable 'Adaptive / Smart Recovery' (if supported) so the system ramps up gradually 30–60 minutes before Wake/Home times instead of blasting backup heat.
6. Confirm the clock, time zone, and daylight-saving settings are accurate, avoid consistent manual 'HOLD' overrides that cancel the schedule (use Vacation/Hold only when away for days), and replace thermostat batteries annually where applicable.

## Pitfalls
- Using huge 8 °C setbacks on a heat pump without adaptive recovery, which can trigger costly electric-resistance auxiliary heat every morning.
- Cranking the thermostat to extreme temperatures (e.g. 28 °C) thinking it heats the house faster—ENERGY STAR notes extreme settings do not heat or cool faster, they just make the system run longer/harder and waste energy.
- Lowering temperatures too far in humid rooms without monitoring wall surfaces: **UBA Infobox 10** notes bedrooms generally need **16–18 °C** to avoid moisture/mold issues, keep doors to cooler rooms closed, and only set back at night/away if cold walls do not develop excessive surface humidity.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
