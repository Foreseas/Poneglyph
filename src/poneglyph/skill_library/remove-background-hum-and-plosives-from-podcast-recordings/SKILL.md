---
name: remove-background-hum-and-plosives-from-podcast-recordings
description: "use this when cleaning spoken-word podcast or voiceover tracks to tame low-frequency rumble, mains hum, sharp P/B plosives, and uneven loudness without metallic artifacts. Not for forensic audio restoration or music mastering."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "audio, podcast, editing, audacity, loudness"
  example-task: "Clean a 45-minute two-host interview track in Audacity and normalize it to -16 LUFS stereo."
---
# Remove background hum and plosives from podcast recordings

## When to use / not
- A recorded voice track has AC/fan hum, microphone bumps, harsh P-pops, or inconsistent volume levels.
- You are mixing multi-track musical instruments or mastering commercial broadcast cinema stems.

## Steps
1. Duplicate the raw recording first so you never overwrite the original untouched WAV/FLAC master.
2. Apply a gentle high-pass (low-cut) filter at 75–90 Hz (12–18 dB/octave) to remove desk rumble, air conditioning thump, and sub-bass plosive energy without thinning the voice.
3. Inspect a spectrum analyzer first and apply narrow notch filters ONLY to actually measured mains-hum frequencies (e.g., 50/100/150 Hz in 50 Hz regions or 60/120/180 Hz in 60 Hz regions) rather than heavy broadband noise reduction.
4. If steady room hiss remains, sample 1–2 seconds of pure room tone and apply light noise reduction (6–9 dB max reduction) so consonants do not sound watery or robotic; tame individual P/B pops with localized volume dips or a high-pass envelope.
5. Apply mild voice compression (ratio ~2.5:1–3:1, gentle threshold), normalize to your target platform's spec (commonly -16 LUFS stereo or -19 LUFS mono, true peak <= -1 dBTP), and separately measure integrated LUFS and True Peak on the final encoded export file.

## Pitfalls
- Cranking noise reduction above 15–18 dB, which creates unmistakable 'underwater' or metallic phase artifacts on every word.
- Using a hard noise gate that chops off quiet breath starts and drops the room to unnatural dead silence between sentences.
- Normalizing only by peak amplitude instead of integrated LUFS loudness, leaving your episode much quieter or louder than other shows.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
