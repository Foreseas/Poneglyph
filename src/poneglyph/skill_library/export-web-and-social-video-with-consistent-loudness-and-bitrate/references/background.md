# Export web and social video with consistent loudness and bitrate: background

## Notes
Clean H.264 `yuv420p`, `faststart`, sensible VBR bitrate, and -14 LUFS audio survive aggressive social-platform transcoding with far fewer artifacts.

## Result format
A verified, fast-starting MP4 export with crisp video encoding and consistent -14 LUFS stereo audio.

## Failure cases
- Exported video looks slightly washed out on macOS QuickTime vs. Windows: tag explicit color metadata (`color_primaries=bt709`, `color_trc=bt709`, `colorspace=bt709`) on export.
- Dialogue peaks clip above 0 dBFS: add a gentle true-peak limiter set to `-1.0 dBTP` on the master audio bus before rendering.

## Sources (checked 2026-12-23)
- YouTube Help: Recommended Upload Encoding Settings (https://support.google.com/youtube/answer/1722171)
- ITU-R BS.1770 / EBU R128 Loudness Overview (https://tech.ebu.ch/loudness)
