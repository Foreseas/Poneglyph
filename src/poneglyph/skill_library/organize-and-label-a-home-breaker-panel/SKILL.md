---
name: organize-and-label-a-home-breaker-panel
description: "use this when a residential electrical breaker panel (Sicherungskasten) has missing, faded, or inaccurate labels and you want to map every circuit cleanly without touching any live wiring. Not for rewiring, replacing breakers, or opening the panel dead-front cover."
metadata:
  version: "1.0.2"
  status: "partial"
  basis: "ESF How Safe Is Your Home (2025 PDF), IET Consumer Units guidance, NEC 408.4(A) circuit directory summary & NFPA labeling blog, CPSC GFCI fact sheet (099_0.pdf), and DIN VDE 0100-410 overview (elektrikerwissen.de)"
  not-checked: "examples were not executed; dead-front/dry-hands workflow, helper lamp-mapping caveats, DE 3-pole stove note, and calibrated two-pole voltage-tester failure case rely on general residential electrical safety practice rather than direct quotes in the cited pages"
  resources: "references/background.md"
  tags: "household, safety, breaker-panel, electrical-mapping, home-maintenance"
  example-task: "You moved into an older apartment with handwritten illegible labels in the Sicherungskasten and want an accurate room-by-room circuit chart."
---
# Map and label a home circuit breaker panel safely

## When to use / not
- Use to create a clear, durable circuit directory for emergencies and appliance maintenance.
- Not for opening the inner cover, tightening terminals, replacing circuit breakers/RCDs, or troubleshooting hot/buzzing breakers—**stop and call a licensed electrician**.

## Steps
1. **Safety boundary:** keep the panel's inner protective cover (**dead-front**) closed at all times; only toggle external breaker handles with dry hands while standing on a dry surface. Never touch exposed conductors.
2. **Record original breaker positions and identify critical loads first:** take a clear photo of every breaker's current ON/OFF state, identify medical/critical loads (CPAP, aquarium, sump pump, server/NAS, freezer), shut down PCs/appliances cleanly, and **never switch ON a breaker that was already OFF or tripped** (it may be isolated for a fault or maintenance).
3. Note the **RCD / FI-Schutzschalter** (residual-current device) and main breaker positions first, and number every breaker slot on a draft worksheet (e.g., `F1`, `F2`, `F3` matching the DIN rail markings in DE/EU panels, or panel slot numbers in US/UK panels).
4. Work with a helper: switch **one previously-ON breaker OFF at a time**, map which lights and outlets lose power with a plug-in lamp (note: a lamp maps circuit labels only—it **never proves safe electrical isolation** for wiring work), record them, and return that breaker to ON before testing the next. **Stop and call a licensed electrician** if feeds behave unpredictably or an unknown circuit stays live.
5. Identify dedicated high-load circuits explicitly (in DE/EU homes, electric stove/oven is often 3 linked poles / Drehstrom; dishwasher, washing machine, dryer, bathroom, fridge/freezer, heating boiler).
6. Print or neatly write a **permanent, distinguishable circuit legend** (room + function, e.g., `F4: Kitchen – Dishwasher`) and mount it on the face, inside the breaker cabinet door, or in an approved adjacent location (per US NEC 408.4(A) practice), plus save a photo on your phone.

## Pitfalls
- Forgetting to check both upper and lower outlets or balcony/cellar sockets—many apartments share a circuit across adjacent rooms.
- Leaving a previously-ON fridge/freezer breaker switched off (or accidentally energizing a breaker that was originally OFF/tripped)—verify every breaker matches your initial photo afterward.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
