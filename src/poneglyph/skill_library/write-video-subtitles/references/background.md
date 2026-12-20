# Write video subtitles: background

## Notes
Guidelines from broadcasters and streaming services (e.g. BBC subtitle guidelines, Netflix timed text style guides) set line length and reading speed limits. WCAG 2.2 requires captions for prerecorded audio in synchronised media (SC 1.2.2).

## Result format
An SRT or WebVTT file plus a check list: max chars per line, max CPS, events over limits fixed.

## Failure cases
- Fast speech: condense text while keeping meaning.
- Overlapping speakers: use dashes for two speakers in one subtitle.
- Player does not show file: check format (comma vs dot in times) and encoding.

## Sources (checked 2026-12-17)
- BBC Subtitle Guidelines (bbc.github.io/subtitle-guidelines)
- Netflix Partner Help Center, Timed Text Style Guide general requirements (partnerhelp.netflixstudios.com)
- W3C WebVTT specification (w3.org/TR/webvtt1)
