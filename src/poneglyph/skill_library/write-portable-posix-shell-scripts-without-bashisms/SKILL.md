---
name: write-portable-posix-shell-scripts-without-bashisms
description: "use this when writing shell scripts that must run cleanly under `/bin/sh` (dash on Debian/Ubuntu, BusyBox ash on Alpine containers, BSD sh) without failing on Bash-only syntax (`[[`, arrays, `local`, `source`, `pipefail`). Not for linting existing Bash scripts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, shell, posix, sh, scripting, containers"
  example-task: "Your entrypoint script works on macOS/Ubuntu Bash but crashes with `Syntax error: '[' unexpected` inside an Alpine `#!/bin/sh` container; make it POSIX-clean."
---
# Write portable POSIX `/bin/sh` scripts without Bash-only pitfalls

## When to use / not
- Use for container entrypoints, installer scripts, Makefiles, and cross-platform CLI wrappers targeting `#!/bin/sh`.
- Not for complex scripts where Bash 4+ or Python is guaranteed available and clearer (prefer Python over complex shell logic).

## Steps
1. Declare **`#!/bin/sh`** and `set -eu` (note: POSIX.1-2024 added `set -o pipefail`, but older `/bin/sh` implementations such as older `dash` or BusyBox still reject it—check pipeline failures explicitly via temp files or command checks when targeting older shells).
2. **Replace common Bashisms with POSIX equivalents:** use `[ "$a" = "$b" ]` (single `=`, never `[[ ... ]]`), `. ./lib.sh` (not `source`), `printf '%s\n' "$var"` (not `echo -e`/`echo -n`), `$((a + 1))` (not `let`), and `foo() { ...; }` (not `function foo`). Remember `local` is **not** in POSIX `sh`—use prefixed variable names or subshells instead.
3. **Avoid Bash arrays:** use positional parameters (`set -- ...`, `"$@"`) or newline-free delimited iteration; never parse `ls` output—use globbing (`for f in ./*.txt; do [ -e "$f" ] || continue; ...; done`).
4. **Quote every variable expansion (`"$var"`)** and prefix potentially dash-leading arguments with `--` (`rm -f -- "$file"`) to prevent word-splitting and flag-injection bugs.
5. **Test under a strict POSIX shell, not Bash:** run `shellcheck -s sh script.sh` AND execute tests directly with `dash script.sh` or `busybox sh script.sh` (running `bash --posix` still allows several Bash extensions!).
6. Keep POSIX shell scripts short and glue-focused; if you need associative arrays, JSON parsing, or complex error handling, switch to Python or a compiled binary.

## Pitfalls
- Testing a `#!/bin/sh` script on a machine where `/bin/sh` is symlinked to `bash`, then watching it explode on Debian `dash` or Alpine `ash`.
- Using `echo "$var"` on arbitrary strings (fails if `$var` is `-n` or contains backslashes in some `sh` implementations)—always use `printf '%s\n' "$var"`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
