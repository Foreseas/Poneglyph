# Normalize audio loudness for streaming: background

## Notes
LUFS measures perceived loudness with K-weighting and gating (ITU-R BS.1770).

## Result format
Before/after table: integrated LUFS, true peak, LRA, export settings.

## Failure cases
- Platform plays the file quieter: it was louder than their reference and got turned down; that is expected.
- Intersample clipping after MP3/AAC encoding: lower true-peak ceiling.

## Sources (checked 2026-12-21)
- ITU-R BS.1770-5, Algorithms to measure audio programme loudness (itu.int)
- EBU R 128 Loudness normalisation (tech.ebu.ch)
