# Search code fast with ripgrep and fd: background

## Notes
Both tools are fast because they skip ignored files and use parallel directory walking.

## Result format
Command, match count, files changed, diff reviewed.

## Failure cases
- Binary/minified files flood output: -g '!*.min.js' or --max-columns 200.
- Non-UTF-8 files: --encoding latin1.

## Sources (checked 2026-12-21)
- ripgrep user guide (github.com/BurntSushi/ripgrep/blob/master/GUIDE.md)
- fd documentation (github.com/sharkdp/fd)
