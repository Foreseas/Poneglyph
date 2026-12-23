---
name: tame-plosive-pops-and-sibilance-in-vocal-recordings
description: "use this when spoken voiceovers, podcasts, or vocal tracks suffer from booming 'P/B' plosive air blasts or piercing 'S/SH' sibilance and need proper off-axis mic technique, pop-filter spacing, and gentle post-processing. Not for fixing severe room reverb or clipped distortion."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited Shure vocal-recording guide on 2026-12-23"
  resources: "references/background.md"
  tags: "media, audio, podcasting, recording, voice"
  example-task: "Position a condenser podcast mic 15 cm away at a 30-degree off-axis angle with a pop filter and light 6–8 kHz de-essing for crisp narration."
---
# Tame plosive pops and sibilance in vocal recordings

## When to use / not
- Use before and after recording podcasts, tutorials, voiceovers, or sung vocals on condenser or dynamic microphones.
- Not for rescuing hard-clipped digital peaks (0 dBFS) or heavy bathroom-like room echo (treat room reflections first).

## Steps
1. **Aim the microphone slightly off-axis (15–30 degrees) toward the corner of your mouth:** speaking just past the capsule lets high-velocity 'P', 'B', and 'T' air bursts miss the diaphragm while keeping full vocal clarity.
2. **Place a dual-layer nylon or metal pop filter 5–8 cm in front of the mic (and keep mouth 12–18 cm from mic):** a pop filter pressed flush against the mic grille does almost nothing—air needs the gap to disperse.
3. **Audition a gentle high-pass (low-cut) filter around 75–100 Hz with level-matched bypass comparison:** rolling off sub-bass rumble (12–18 dB/oct) trims plosive thumps and desk vibrations; listen carefully to lower the cutoff (e.g., 70–80 Hz) if it thins deep voices.
4. **Tame harsh 'S' and 'SH' peaks with a targeted de-esser (typically 5–9 kHz):** solo the sidechain band to find the exact whistling frequency (often 5.5–7.5 kHz for lower voices, 7–9 kHz for higher voices) and limit gain reduction to **2–5 dB** so the speaker does not develop an artificial lisp.
5. **Fix isolated stubborn pops locally instead of over-processing the whole track:** on a single remaining 'P' thump, automate a brief ~40 ms high-pass cutoff rise (e.g., up to 150–200 Hz) or a narrow clip-gain level dip right on the consonant burst.

## Pitfalls
- Cranking a de-esser past 8–10 dB reduction, turning every 'S' into a dull 'TH' lisp.
- Speaking dead-center 3 cm from an unshielded condenser capsule with no pop filter.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
