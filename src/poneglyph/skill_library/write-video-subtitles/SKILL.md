---
name: write-video-subtitles
description: "use this when creating or checking subtitles or closed captions for a video: transcribing, splitting into readable lines, reading-speed and line-length limits, timing and shot changes, speaker and sound labels for accessibility, and SRT or WebVTT file formats. Not for translating whole scripts or writing video scripts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "media, subtitles, captions, srt, webvtt, accessibility"
  example-task: "Create SRT subtitles for a 5-minute interview video and check them for readability."
---
# Write video subtitles

## Steps
1. **Transcript**: auto-transcribe, then correct names, terms and numbers by listening.
2. **Segment** into subtitle events at natural sentence or clause breaks.
3. **Limits** (common professional guidelines):
   - max 2 lines per subtitle;
   - about 42 characters per line for Latin scripts;
   - reading speed around 15–20 characters per second (lower for children's content);
   - duration between about 1 and 7 seconds.
4. **Line breaks**: keep article+noun, verb+particle and names together; bottom line can be longer.
5. **Timing**: start with the speech, end slightly after; avoid crossing shot changes when possible; small gap between subtitles.
6. **Closed captions (accessibility)**: add speaker IDs when unclear and sound cues in brackets ([door slams], [music]).
7. **Format**:
   - SRT: number, `00:00:01,000 --> 00:00:03,500`, text, blank line.
   - WebVTT: header `WEBVTT`, times with a dot `00:00:01.000`, optional styling and positions.
8. **Check** by watching with subtitles at normal speed.

## Pitfalls
- Verbatim fillers ("um, you know") that slow reading; clean lightly unless verbatim is required.
- Subtitles covering on-screen text; move them up.
- Wrong file encoding; save as UTF-8.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
