---
name: calibrate-microphone-gain-staging-for-voice-recording
description: "use this when setting preamp gain and input levels on a USB microphone or audio interface for podcasts, voiceovers, or calls so speech is clean without clipping or excess hiss. Not for live PA feedback elimination or multi-track music mastering."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; reviewed against cited audio standards on 2026-12-23"
  resources: "references/background.md"
  tags: "media, audio, microphone, gain-staging, podcasting"
  example-task: "Set the preamp gain on an XLR dynamic microphone and audio interface for clean spoken-word recording."
---
# Calibrate microphone gain staging for voice recording

## When to use / not
- Setting up a microphone before recording podcasts, narration, tutorials, or remote interviews.
- Not for live concert front-of-house mixing or complex analog console summing.

## Steps
1. Position the microphone 10 to 15 cm (4 to 6 inches) from your mouth, angled slightly off-axis (around 30 degrees) with a pop filter to reduce plosives.
2. Switch 48V phantom power according to the manuals for your entire signal chain (required for condenser mics and for active inline preamps placed ahead of passive dynamic mics; check ribbon-mic warnings before enabling 48V).
3. Disable automatic gain control (AGC), OS microphone boost, and aggressive noise-gate filters in your OS or recording app.
4. Speak at your normal recording volume while adjusting the hardware preamp gain until average speech sits around -18 to -12 dBFS and loud peaks stay below -6 dBFS.
5. Do a 10-second loudest-laugh or emphasis test to confirm peaks never touch 0 dBFS (digital clipping cannot be cleanly repaired).
6. Record 5 seconds of room silence and verify the noise floor sits comfortably below -55 to -60 dBFS before starting the session.

## Pitfalls
- Recording too hot (peaking near 0 dBFS), causing irreversible digital distortion on emphatic words.
- Setting preamp gain too low and cranking software gain afterward, which amplifies hiss.
- Leaving Zoom or OS auto-gain enabled while recording locally, causing pumping background noise.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
