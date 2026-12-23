# Calibrate a monitor with a colorimeter for accurate photo prints: background

## Notes
Calibration aligns hardware behavior (white point, luminance, gamma), while profiling records the resulting ICC color table for color-managed apps.

## Result format
An active, validated ICC display profile matched to print-viewing luminance (80–120 cd/m2).

## Failure cases
- Prints still look dark after calibration: lower target luminance to 80–100 cd/m2 and soft-proof with the print lab's paper ICC profile.
- Colors look wrong in web browsers or image viewers: verify the app is color-managed and not double-applying profiles.

## Sources
- International Color Consortium (ICC) — Standard Illuminants (D50 ~5000 K) Reference: https://archive.color.org/files/ss84.pdf#page=5
- DisplayCAL Documentation — Calibration Settings: https://displaycal.net/#calibration-settings
