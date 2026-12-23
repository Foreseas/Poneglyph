---
name: read-a-topographic-map-and-set-magnetic-declination-on-a-compass
description: "use this when planning or navigating a backcountry hike with a paper topographic map and baseplate compass and needing to interpret contour lines (ridges, valleys, steepness), orient the map, take a grid bearing, and adjust for magnetic declination so you stay on course if GPS dies. Not for marine nautical charts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "outdoors, navigation, hiking, compass, topographic-map, safety"
  example-task: "Read 1:25,000 topographic contour lines for an alpine day hike and adjust a baseplate compass for a 4-degree east magnetic declination."
---
# Read a topographic map and set magnetic declination on a compass

## When to use / not
- Use before and during backcountry hikes, off-trail travel, or poor-visibility mountain terrain where phone batteries or GPS signals can fail.
- Not for maritime navigation (different chart datums/variation rules) or avalanche terrain assessment.

## Steps
1. **Read contour lines as 3D terrain:** every contour connects points of equal elevation (check the **contour interval**). Closely packed lines = steep slope; wide spacing = gentle ground; closed concentric rings = summit/hilltop (or a **depression**, usually marked with inward hachure ticks); V-shapes pointing **uphill** = valley/stream, V-shapes pointing **downhill** = ridge/spur.
2. **Distinguish True North, Grid North, and Magnetic North:** check the map's north-arrows diagram and scale (e.g., `1:25,000` = 4 cm per km), and look up the **current** local magnetic declination (which drifts yearly). When measuring bearings off map grid lines, use the **grid-to-magnetic (GM) angle**—not True-to-Magnetic—and apply it **once**.
3. **Orient the map to the real terrain:** align your compass bezel to North, place the compass edge parallel to the map's North-South grid lines, and rotate map + compass together until the red magnetic needle sits inside the orienting arrow (accounting for declination) — now terrain features on the map match what you see around you.
4. **Convert a map grid bearing to a field magnetic bearing (apply the GM angle once):** align the baseplate Start -> Destination, rotate the bezel so orienting lines match map Grid North, then apply the current **grid-to-magnetic angle** (if using a compass with built-in declination adjustment, do not add/subtract a second time). Example: if Magnetic North is **4° East** of Grid North, a **090° grid** bearing becomes **086° magnetic** (subtract East, add West).
5. **Follow the bearing using intermediate landmarks (leapfrogging):** hold the compass level away from metal/phones/magnets, turn your body until 'Red is in the Shed' (red needle inside orienting arrow), sight a distinct tree or boulder along the direction-of-travel line, walk to it, and repeat.

## Pitfalls
- Holding the compass next to a smartphone, smartwatch magnet, trekking pole, or metal belt buckle — deflects the needle 20-90 degrees silently.
- Forgetting magnetic declination in regions where it exceeds 10-20 degrees (e.g. Pacific Northwest, Northern Canada, New Zealand), causing you to miss your target by hundreds of meters per kilometer.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
