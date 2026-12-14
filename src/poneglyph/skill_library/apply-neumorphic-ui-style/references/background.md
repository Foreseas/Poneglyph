# Background: neumorphic interfaces

## Notes
Neumorphism (about 2019-2020) simulates soft plastic: a light source top-left creates a light shadow on one side and a dark shadow on the other. Its signature is low contrast, which is exactly what WCAG non-text contrast is about. Treat the soft shadows as decoration and add real cues.

## Result format
Token table, component states (rest, hover, pressed, selected, focus, disabled) with the non-shadow cue for each, measured contrast ratios, and the forced-colors / prefers-contrast handling.

## Failure cases
- Stakeholder rejects borders as "not neumorphic": use accent fills for primary actions and icons with 3:1, and keep borders only in prefers-contrast: more and forced colors; document the residual risk.
- Many controls on one screen: switch to a flat variant; neumorphism does not scale to dense forms.

## Sources (checked 2026-12-13)
- WCAG 2.2 SC 1.4.11 Non-text Contrast and Understanding document: https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html
- WCAG 2.2 SC 1.4.3, 2.4.7, 4.1.2.
- Contrast ratios computed with the WCAG relative luminance formula.
