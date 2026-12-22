---
name: normalize-audio-loudness-for-streaming
description: "use this when you publish audio or video and need consistent loudness across episodes or platforms: integrated LUFS targets, true-peak ceilings, loudness range and measuring with free tools such as ffmpeg loudnorm. Not for creative music mixing or broadcast compliance certification."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "audio, loudness, lufs, mastering, media-production"
  example-task: "Bring a spoken-word episode to -16 LUFS integrated with a -1 dBTP ceiling."
---
# Normalize audio loudness for streaming

## When to use / not
- Use for creators publishing to streaming or video platforms.
- Not for broadcast QC sign-off.

## Steps
1. Measure integrated loudness (whole program), short-term peaks and true peak with a BS.1770 meter (in FFmpeg, enable true-peak measurement explicitly: `ffmpeg -i in.wav -af ebur128=peak=true -f null -`, or use a DAW true-peak meter).
2. Match your target loudness to the **actual delivery platform's current spec** (e.g. commonly ~-14 LUFS for Spotify/YouTube, ~-16 LUFS for Apple Podcasts/spoken stereo, -23 LUFS for EBU R 128 broadcast—always verify the destination's spec).
3. Keep true peak at or below -1 dBTP (-2 dBTP if the file will be lossy encoded at low bitrate).
4. Control dynamics first with gentle compression on speech, then apply gain or a two-pass loudnorm to reach the target.
5. Check loudness range (LRA): spoken word about 5–10 LU is comfortable on phones.
6. Re-measure the final exported file, not the project.

## Pitfalls
- Peak normalization to 0 dBFS: loudness still varies wildly between episodes.
- Hitting the target with a brickwall limiter alone: pumping and distortion.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
