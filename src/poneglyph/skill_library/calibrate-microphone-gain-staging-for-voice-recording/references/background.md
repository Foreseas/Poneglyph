# Calibrate microphone gain staging for voice recording: background

## Notes
In 24-bit digital recording, 12 to 18 dB of headroom costs virtually nothing in dynamic range while preventing clipping. Loudness targets (-16 LUFS stereo / -19 LUFS mono for podcasts) are applied in post-production, not by overloading input gain.

## Result format
A verified input gain setting (noted by dial position), test clip peaking between -12 and -6 dBFS, and noise floor below -55 dBFS.

## Failure cases
- Dynamic mic still sounds too quiet at 85% interface gain—add an inline preamp (such as a Cloudlifter/FetHead) or move closer to the capsule.
- Noise floor exceeds -50 dBFS—turn off nearby fans, move away from laptop vents, and check for USB ground-loop hum.
- Plosives still pop—angle the mic further off-axis and increase pop-filter spacing to 5 cm from the grille.

## Sources
- Shure SM7B User Guide (Gain & Preamp Requirements): https://pubs.shure.com/guide/SM7B/en-US
- EBU Tech 3341 — Loudness Metering (R 128): https://tech.ebu.ch/publications/tech3341
- Audacity Manual — Meter Toolbars and Recording Levels: https://manual.audacityteam.org/man/meter_toolbars.html
