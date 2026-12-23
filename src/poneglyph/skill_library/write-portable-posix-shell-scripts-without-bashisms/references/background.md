# Write portable POSIX `/bin/sh` scripts without Bash-only pitfalls: background

## Notes
`shellcheck -s sh` catches almost every non-POSIX construct automatically; pair it with `checkbashisms` (Debian devscripts) in CI.

## Result format
POSIX-compliant `#!/bin/sh` script passing `shellcheck -s sh` with 0 warnings and verified under `dash`/`ash`.

## Failure cases
- `local` keyword rejected on strict historic `sh`: although widely supported in `dash`/`ash`, avoid `local` in strict POSIX scripts by prefixing function variables clearly and `unset`ting if needed.
- GNU-only tool flags (`sed -i`, `readlink -f`, `grep -P`) fail on BusyBox/macOS: stick to POSIX flags or write to a temp file and `mv`.

## Sources (checked 2026-12-23)
- IEEE Std 1003.1 Shell Command Language Specification (https://pubs.opengroup.org/onlinepubs/9699919799/)
- ShellCheck Wiki SC3040 & Debian `dashAsBinSh` Reference (https://www.shellcheck.net/wiki/SC3040 ; https://wiki.debian.org/DashAsBinSh)
