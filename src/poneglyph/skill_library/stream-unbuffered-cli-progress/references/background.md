# Stream unbuffered CLI progress: background

## Notes
Block buffering on non-TTY pipes is the #1 reason live CLI wrappers look hung until exit.

## Result format
Wrapper/script changes for unbuffered flushing, TTY/NO_COLOR detection, Windows-safe formatting, and a pipe test confirming live output.

## Failure cases
- Child process ignores env vars: flush explicitly or wrap with `stdbuf -oL` on Linux.
- Garbled Unicode on Windows: force UTF-8 or use ASCII symbols.

## Sources (checked 2026-12-20)
- Python docs, command line `-u` and `PYTHONUNBUFFERED` (docs.python.org)
- NO_COLOR standard (no-color.org)
- Microsoft Learn, Console Virtual Terminal Sequences (learn.microsoft.com)
