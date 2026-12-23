# Color grade Log footage using waveform and vectorscope monitors: background

## Notes
The Vectorscope skin-tone indicator line (~11 o'clock) is a helpful orientation reference for neutral lighting, though real skin tones vary with lighting color temperature, wardrobe reflections, and individual complexion.

## Result format
Rec.709 graded timeline with clean CST/technical transform, balanced RGB Parade neutrals, skin tones aligned on vectorscope indicator, and zero unintentional clipping.

## Failure cases
- 8-bit Log footage shows ugly color banding in skies—keep grading adjustments subtle, avoid heavy secondary HSL qualifiers, and consider filming 10-bit Log or standard profile on 8-bit cameras.
- Mixed indoor tungsten + window daylight turns half the face orange and half blue—balance skin tone on the key light side and use a soft feathered power window only if distracting.
- Exported video looks washed out in QuickTime on macOS—check DaVinci Resolve / Premiere Rec.709-A (1-1-1 vs 1-2-1 NCLC) color-management export tags.

## Sources (checked 2026-12-23)
- Blackmagic Design DaVinci Resolve Training & Color Management Guides: https://www.blackmagicdesign.com/products/davinciresolve/training
- Adobe Premiere Pro — Working with Video Scopes: https://helpx.adobe.com/premiere/desktop/correct-color/monitor-and-compare-color/working-with-video-scopes.html
- ITU-R BT.709 Standard Overview (HDTV Colorimetry): https://www.itu.int/rec/R-REC-BT.709/
