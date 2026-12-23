---
name: export-web-and-social-video-with-consistent-loudness-and-bitrate
description: "use this when rendering edited 1080p or 4K video for YouTube, Vimeo, LinkedIn, or web embeds and needing clean H.264/MP4 settings, Rec.709 color, fast-start web streaming, and -14 LUFS integrated audio loudness so platforms do not crush quality or pump audio. Not for theatrical DCP mastering."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "video, audio, export, ffmpeg, youtube, social-media"
  example-task: "Export a 1080p30 explainer video with AAC audio normalized to -14 LUFS (-1 dBTP peak) and faststart MP4 metadata so it streams immediately without muddy compression."
---
# Export web and social video with consistent loudness and bitrate

## When to use / not
- Use at the final render/export stage in DaVinci Resolve, Premiere Pro, Final Cut, or FFmpeg for web and social distribution.
- Not for broadcast TV delivery (EBU R128 -23 LUFS / ATSC A/85 -24 LKFS) or cinema DCP packages.

## Steps
1. **Match timeline frame rate and resolution strictly:** never change frame rate on export (e.g., 24 fps -> 30 fps creates stutter). Use progressive scan (`1080p` or `2160p`), square pixels (1:1), and standard **Rec.709** color space for **SDR** deliverables.
2. **Choose web-safe container and codec:** export `.mp4` with **H.264 (AVC)** High Profile, `yuv420p` 8-bit pixel format (for universal browser/mobile playback), and enable **Fast Start (`-movflags +faststart`)** so the `moov` atom sits at the file front for instant streaming playback.
3. **Set target bitrate sensibly (or CRF 18-20):** use 2-pass VBR or Constant Rate Factor (`CRF 18-20`) rather than bloated 100 Mbps files or starved 2 Mbps files — for 1080p 24-30 fps, **8-12 Mbps** (12-15 Mbps for 60 fps) and for 4K 24-30 fps, **35-45 Mbps** preserves detail cleanly through platform re-encoding.
4. **Normalize audio to a consistent target (e.g., −14 LUFS integrated, −1.0 dBTP true peak as an illustrative web target):** export stereo AAC-LC at **48 kHz, 192–320 kbps** so dialogue stays consistent across platforms (exact normalization behavior varies by platform).
5. **Spot-check the rendered MP4 outside your editor:** play the final file in VLC or a browser, check A/V sync at the end of the timeline, verify black levels/gamma did not wash out, and measure integrated loudness and true peak with `ffmpeg -i out.mp4 -vn -af ebur128=peak=true -f null -`.

## Pitfalls
- Exporting 10-bit 4:2:2 H.264 for web upload — many mobile browsers and social players show a black screen or fail to decode it.
- Skipping loudness normalization so your spoken intro is -26 LUFS and viewers have to crank volume to 100%.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
