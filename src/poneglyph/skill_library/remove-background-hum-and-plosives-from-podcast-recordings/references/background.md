# Remove background hum and plosives from podcast recordings: background

## Notes
Prevention beats post-processing: positioning a dynamic mic 10–15 cm away slightly off-axis with a pop filter substantially reduces plosives before recording.

## Result format
Cleaned voice master exported at target loudness (-16 LUFS stereo / -19 LUFS mono, true peak <= -1 dBTP) with raw backup preserved.

## Failure cases
- Heavy reverberation/room echo—noise reduction cannot remove reverb well; use a dedicated de-reverb pass sparingly and add soft furnishings before the next session.
- Severe digital clipping (flat-topped waveforms)—a de-clipper can slightly soften harshness, but severe distortion usually requires re-recording key lines.
- Two speakers bleed into each other's mics—automate subtle track ducking (-6 to -10 dB on the silent mic) instead of hard muting.

## Sources (checked 2026-12-23)
- Audacity Manual Noise Reduction and Filter Curve EQ: https://manual.audacityteam.org/man/noise_reduction.html
- Apple Podcasts Audio Technical Requirements (Loudness -16 LUFS): https://podcasters.apple.com/support/893-audio-requirements
- AES TD1008 — Recommendation for Loudness of Internet Audio Streaming and On-Demand Distribution: https://www.aes.org/technical/documents/AESTD1008.1.20-05.pdf
