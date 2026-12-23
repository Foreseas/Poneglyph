---
name: reset-tripped-circuit-breakers-and-rcds
description: "use this when power fails in part of a home and you need to find and reset a tripped miniature circuit breaker or residual-current device (RCD/FI), isolate the faulty appliance and know when to call an electrician. Not for opening the panel, rewiring or repairing appliances."
metadata:
  version: "1.0.2"
  status: "partial"
  basis: "ESF How Safe Is Your Home (2025 PDF), IET Consumer Units guidance, NICEIC consumer-unit guide, CDC natural-disaster electrical safety (wet/flooded circuits), and DIN VDE 0100-410 overview (elektrikerwissen.de)"
  not-checked: "examples were not executed; cumulative-leakage / shared-neutral diagnosis note, outdoor rain-ingress failure case, and whole-house grid-outage check are general practical guidance not verbatim in cited pages"
  resources: "references/background.md"
  tags: "household, electrical-safety, fuse-box, troubleshooting, home-maintenance"
  example-task: "The kitchen and bathroom lost power after plugging in a kettle; find which RCD tripped and which appliance causes it."
---
# Reset tripped circuit breakers and RCDs

## When to use / not
- Use for consumer units / breaker panels in homes and flats.
- Not for any work behind the panel cover.

## Steps
1. Locate the consumer unit; a tripped switch sits in the middle or OFF position. RCDs (FI) have a test button (`T`/`TEST`) and protect one or more circuits against earth leakage.
2. **Stop before resetting** if there is water/dampness near the panel or outlets, heat, visible arcing/sparks, or any burning odor—leave the breaker OFF and call a licensed electrician immediately. **Never enter standing water or turn power on/off while standing in water** (per CDC). Otherwise **unplug** devices completely on the affected circuit (not just switch them off, per IET).
3. Switch the tripped breaker fully **OFF**, then firmly **ON** once (handle direction varies by region and brand). If it trips again immediately (or trips repeatedly), **leave it OFF** and call an electrician.
4. Reconnect devices one by one cautiously: cumulative leakage across multiple appliances or shared-neutral wiring can also trip an RCD, so do not diagnose a single appliance as faulty from reconnection order alone without checking it separately or having it tested.
5. Breaker trips under load only (several heaters, kettle + oven): overload; spread devices across circuits.
6. Test RCDs using the `T`/`TEST` button at the interval on the device label (guidance varies: **ESF (UK)** recommends **every 3 months**; **IET (UK)** recommends **at least every 6 months**). If the device does not cut power or will not reset, call a registered electrician.

## Pitfalls
- Holding a breaker ON by force or taping it: fire and electrocution risk.
- Ignoring warm, buzzing, or burnt-smelling sockets.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
