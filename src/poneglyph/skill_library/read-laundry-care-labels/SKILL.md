---
name: read-laundry-care-labels
description: "use this when you need to decode the care symbols on a garment label one by one: wash tub with temperatures and bars, triangle for bleaching, square for drying, iron with dots, and circle for professional cleaning, including North American symbol differences. Not for repairing clothes or buying appliances."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "GINETEX care symbols (ISO 3758:2023); ISO 3758:2023 abstract; Woolmark washing instruction symbols; Canadian Office of Consumer Affairs care symbol guide (older North American temperatures); ASTM D5489 scope; 16 CFR 423.6 US Care Labeling Rule. Live sources opened 2026-12-27; see references/background.md."
  not-checked: "examples were not executed; practical sorting, detergent dosing by water hardness, and blood/protein stain tips were moved out of scope or generalized because they are laundry practice rather than label decoding and were not backed by an opened source; the FTC guidance pages returned 404, so the eCFR text of 16 CFR 423.6 was used instead"
  resources: "references/background.md"
  tags: "household, laundry, care-labels, washing, textiles, clothing-care"
  example-task: "Explain the care label of a wool jumper and how to wash it."
---
# Read laundry care labels

## Symbols (ISO 3758 / GINETEX)
| Symbol | Meaning |
|---|---|
| Tub | washing; number = maximum °C; hand in tub = hand wash (ambient, about 20–30 °C, or 40 °C if marked); crossed = do not wash |
| Bars under tub | one bar = milder cycle (easy-care); two bars = very mild cycle (e.g. wool); no bar = normal cycle |
| Triangle | bleaching; empty = any bleach (chlorine and oxygen); two oblique lines = oxygen bleach only, no chlorine bleach; crossed = do not bleach |
| Square | drying; circle inside = tumble dry (dots = heat: two dots normal, one dot mild/reduced heat); crossed-out circle = do not tumble dry; horizontal line = flat dry; vertical line = line dry; extra horizontal line at top = drip dry; diagonal line in a corner = dry in the shade |
| Iron | dots = maximum soleplate temperature: 1 dot 120 °C, 2 dots 160 °C, 3 dots 210 °C (ISO 3758:2023); older or North American labels may show 110 / 150 / 200 °C; crossed = do not iron |
| Circle | professional cleaning; P or F = dry-cleaning solvents, W = professional wet cleaning; bars = milder process; crossed = do not dry-clean or do not wet-clean |

## Steps
1. Find the label (often inside a side seam) and read it before the first wash.
2. Identify each of the five symbol groups present: tub, triangle, square, iron, circle.
3. Read the number in the tub as the maximum washing temperature, and the bars as the required gentleness of the cycle.
4. Check bleaching: crossed means bleach-free detergent only; lines mean no chlorine bleach.
5. Check drying: tumble dry with dot count, or the natural drying lines; a crossed tumble symbol means do not tumble dry.
6. Check ironing dots and any professional-cleaning letters, then follow the strictest instruction on the label.

## Pitfalls
- Ignoring bars under the tub and using a normal cycle for a mild or very mild symbol.
- Reading the tub number as a recommended rather than a maximum temperature.
- Assuming older ironing-dot temperatures (110/150/200 °C) match ISO 3758:2023 (120/160/210 °C); follow the label and use the lower setting if unsure.
- Treating professional-cleaning letters (P, F, W) as instructions for home washing.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
