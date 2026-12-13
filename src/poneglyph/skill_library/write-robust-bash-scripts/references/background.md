# Background: robust bash scripts

## Version notes

- `inherit_errexit`: bash 4.4 and later. On bash 3.2 (still the macOS system bash) it does not exist; there, check each command substitution explicitly.
- `lastpipe`: bash 4.2 and later; only effective when job control is off (scripts, not interactive shells).
- `curl --fail-with-body`: curl 7.76.0 and later; it exits 22 on HTTP >= 400 and still writes the body. `--fail` and `--fail-with-body` are mutually exclusive. The manpage notes that `--fail` is not fail-safe for 401 and 407 with some authentication flows.
- `set -o pipefail` is in POSIX since the 2024 edition, but dash and older busybox sh may lack it; start scripts with `#!/usr/bin/env bash` when you rely on it.

## Why errexit is ignored in a function called from a condition

The bash manual says errexit is ignored when the failing command is part of the test in `if`/`while`/`until`, part of an `&&`/`||` list except after the last operator, or inverted with `!`. "Ignored" applies to everything executed in that context, including the full body of a function called there. Calling `migrate || notify_failure` therefore turns off errexit inside `migrate`, and each failing step in it runs on; only the last command's status reaches `||`. Fix by returning explicitly per step, or call the function plainly and catch the failure with an ERR trap.

## Exit status of common tools

| Tool | Exit 0 although something is wrong | Non-zero although fine |
| --- | --- | --- |
| curl | HTTP 4xx/5xx without `-f` | - |
| sed, awk | pattern did not match | - |
| jq | result is `null` or `false` (use `-e`) | - |
| grep | - | no match (1); `-c` prints 0 and exits 1 |
| diff | - | files differ (1), which is the normal "found difference" case |
| head on a pipe | - | upstream gets SIGPIPE: 141 under pipefail |
| `timeout` | - | 124 when the time ran out |

## Negative-case recipe

1. Copy the script into a temp directory.
2. Put a stub for the external command first on PATH that exits 1 (`printf '#!/bin/sh\nexit 1\n'`), or point the URL at a path that returns 404.
3. Run and assert `$? -ne 0` and that stderr names the failing step.
4. Repeat for each check. Use a fresh temp directory per run; do not reuse PATH shims that call themselves.

## Other traps

- Unquoted `$var` splits and globs; quote every expansion, use arrays for argument lists: `args=(--flag "$value"); cmd "${args[@]}"`.
- `cd dir` without a check followed by `rm -rf ./*` deletes the wrong place: `cd dir || die`.
- `set -u` fails on unset optional variables; use `${VAR:-}` for those.
- `trap cleanup EXIT` runs on normal exit and on errexit; add `INT TERM` if a signal must also clean up.
- `source`d scripts share the caller's `set` options; do not set `-e` in a file meant to be sourced into an interactive shell.
