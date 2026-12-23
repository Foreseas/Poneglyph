---
name: sync-external-audio-tracks-with-camera-video-using-clap-slates
description: "use this when recording video on a camera and spoken audio separately on a dedicated recorder, lavalier, or USB mic and needing clean zero-drift synchronization using matching 48 kHz sample rates, visible clap slates, and waveform alignment. Not for multi-camera genlock SMPTE timecode studios."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "video, audio, filmmaking, syncing, production, editing"
  example-task: "Record a two-camera interview with an external Zoom/Tascam recorder and sync all tracks to exact frame accuracy in post without audio drift."
---
# Sync external audio tracks with camera video using clap slates

## When to use / not
- Use for interviews, tutorials, talking-head shoots, or live acoustic sessions recorded with separate camera and audio gear.
- Not for live broadcast switchers requiring hardware genlock/tri-level sync.

## Steps
1. **Set ALL audio recorders and cameras to 48 kHz / 24-bit BEFORE hitting record:** 48,000 Hz is the video standard (if a track was recorded at 44.1 kHz, properly resample it in your NLE/DAW rather than letting it play at the wrong speed)—note that matching nominal sample rates still leaves minor **independent crystal clock drift** over long takes unless devices are timecode/genlock-synced.
2. **Keep camera scratch audio turned ON:** leave the camera's built-in mic recording a reference ('scratch') track at low gain so NLE auto-sync tools (Resolve, Premiere, FCP) have a waveform to match against.
3. **Clap loudly in clear view of EVERY camera at the start of every take:** press record on audio first, then cameras, state the take name, and make **one crisp hand clap** (or clapperboard snap) visible in frame so you can align the sharp audio transient cleanly to the exact **video frame** where palms/sticks meet.
4. **Add a tail slate on long takes (>20 minutes):** clap once again at the end of very long interviews so you can instantly verify zero clock drift between consumer crystal oscillators.
5. **Align, mute scratch audio, and link/compound clips in your editor:** run auto-sync by waveform (or align the exact clap spike to the frame where palms touch), mute or delete the noisy camera scratch track, and link the clean audio to the video clip BEFORE making any timeline cuts.

## Pitfalls
- Muting the camera's onboard mic to 'save space' — breaks automatic waveform syncing in editing software.
- Importing 44.1 kHz audio without proper sample-rate conversion (or ignoring independent quartz clock drift across long 30+ minute takes).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
