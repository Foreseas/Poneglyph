---
name: convert-video-files-with-ffmpeg
description: "use this when converting, compressing, trimming, resizing or extracting audio from video files with FFmpeg on the command line: choosing codecs such as H.264, H.265 or AV1, containers like MP4 or WebM, CRF quality, presets, scaling, cutting without re-encoding, audio settings, and checking output. Not for video editing with timelines."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "media, ffmpeg, video-conversion, codecs, compression, command-line"
  example-task: "Convert a MOV screen recording to a smaller MP4 for sharing."
---
# Convert video files with FFmpeg

## Basics
- Inspect: `ffprobe -hide_banner in.mov`
- Convert to MP4 H.264: `ffmpeg -i in.mov -c:v libx264 -crf 23 -preset medium -c:a aac -b:a 128k -movflags +faststart out.mp4`

## Options
- **CRF**: lower = better quality/larger (H.264 typical 18–28).
- **Preset**: slower = better compression (`slow`, `medium`, `fast`).
- **Scale**: `-vf scale=1280:-2` keeps aspect ratio, even height.
- **Trim**: `-ss 00:00:10 -to 00:00:30`; without re-encoding add `-c copy` (cuts at keyframes).
- **Extract audio**: `ffmpeg -i in.mp4 -vn -c:a libmp3lame -q:a 2 out.mp3`
- **Remove audio**: `-an`
- **Frame rate**: `-r 30`
- **H.265**: `-c:v libx265 -crf 28`; **AV1**: `-c:v libsvtav1 -crf 32`
- **Web compatibility**: H.264 + AAC in MP4 with `+faststart`.

## Steps
1. Inspect input (codec, resolution, fps, audio).
2. Choose target format and quality.
3. Convert a short sample (`-t 10`) to test.
4. Run full conversion; check output with ffprobe and playback.
5. Keep originals.

## Pitfalls
- Overwriting files unintentionally (use `-n` or confirm).
- Odd dimensions causing encoder errors (use `-2`).
- Licensing/patent considerations for some codecs.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
