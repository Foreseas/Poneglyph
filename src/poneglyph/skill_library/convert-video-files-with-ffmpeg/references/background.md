# Convert video files with FFmpeg: background

## Notes
FFmpeg is a widely used open-source multimedia framework. CRF controls quality for x264/x265.

## Result format
Command used, input/output properties, size comparison.

## Failure cases
- Encoder missing: check `ffmpeg -encoders`.
- Audio out of sync: check timestamps, re-encode.
- Large output: increase CRF or lower resolution.

## Sources (checked 2026-12-18)
- FFmpeg documentation (ffmpeg.org/documentation.html)
- FFmpeg Wiki, H.264 encoding guide (trac.ffmpeg.org/wiki/Encode/H.264)
