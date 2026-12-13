---
name: write-robust-bash-scripts
description: "Use this when writing, reviewing or debugging a bash script that must stop on failure or whose exit code is used as proof: CI gates, deploy and migration scripts, cron jobs, check commands. Covers where set -euo pipefail silently does nothing (functions called in if/||/&&, local x=$(...), command substitution without inherit_errexit, ((i++)) at zero), tools that exit 0 on failure (curl without --fail, sed, jq without -e), tools that exit non-zero on success (grep with no match, pipefail plus head giving 141), lost variables in piped while-read loops, check scripts that pass on a missing input or an empty loop, and how to prove a check fails by running a negative case. Verified on bash 5.2."
metadata:
  version: "1.1.1"
  tags: "bash, shell-script, set-e, errexit, pipefail, exit-code, inherit-errexit, curl-fail, sigpipe, ci-gate, cron, trap, shellcheck"
  requires: "code-reading"
  example-task: "Our deploy script has set -euo pipefail but kept going after a failed migration step and shipped a broken release; make failures really stop it."
  resources: "references/background.md"
  status: "verified"
  verified-by: "bash 5.2.37 behaviour reproduced on Linux (errexit, pipefail, inherit_errexit, lastpipe cases), curl manpage (--fail, --fail-with-body, added 7.76.0), read 2026-12-12; blind paired evaluation 2026-12-12: 2 probes, with-skill 20/20 and 20/20 vs 19/20 and 20/20 without; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without and 20/20 with the previous version"
  not-checked: "bash 3.2 (macOS default) and dash or busybox sh behaviour"
---

# Write robust bash scripts

Inputs: the script, how it is run (CI, cron, ssh, sourced or executed), the bash
version, and which exit code or output someone relies on. Output: a script whose
failures stop it or are handled on purpose, plus one negative test per check.

## Decision rules

- `set -euo pipefail` is a safety net with holes, not error handling. Every step whose failure matters gets an explicit check: `cmd || die "cmd failed"`.
- Add `shopt -s inherit_errexit` (bash 4.4+) right after `set -e`; without it `x=$(false; other)` runs on and only the last command's status counts. It does not help where errexit is off: `v=$(false; echo ok) || die` still yields `ok`, so chain with `&&` inside the substitution.
- Exit-code proof needs a tool that exits non-zero on failure: `curl -fsS` (or `--fail-with-body`, curl 7.76.0+), `jq -e`, `test`/`cmp`, `grep -q` on one input (it exits 0 on a match even when another input failed to open); `jq -e` also passes `0`, `[]` and `{}`, so test the shape. `curl -sS`, `sed`, `awk`, `jq` without `-e` exit 0 on HTTP 500, no match or `null`.
- A check only counts once you have seen it fail: run it against a known-bad input and confirm a non-zero exit.
- Keep stdout and stderr separate when a later step parses output; `2>&1` mixes warnings into data.

## Where set -e silently does nothing (bash 5.2, reproduced)

| Code | What happens | Write instead |
| --- | --- | --- |
| `local v=$(cmd)` / `export v=$(cmd)` | status of `local` (0) wins, script continues | `local v; v=$(cmd)` |
| `f \|\| notify`, `if f`, `f && x`, `! f` | errexit is off for the WHOLE body of `f`, every failing line inside is ignored | inside `f`: `step \|\| return 1` per step |
| `x=$(a; b)` without `inherit_errexit` | `a` fails, `b` runs, `x` gets both outputs and `b`'s status | `shopt -s inherit_errexit` |
| `((i++))` when `i` is 0 | expression is 0, status 1, script EXITS | `i=$((i + 1))` |
| `[ -n "$x" ] && echo hi` as last line of a function | function returns 1, caller exits | `if [ -n "$x" ]; then echo hi; fi` |
| `cmd \| head -n1`, `producer \| grep -q x` with pipefail | producer may get SIGPIPE (status 141) if it is still writing when the reader exits; a short producer gives 0, so the result varies | read the needed value without an early-closing reader, or treat 141 explicitly |
| `n=$(grep -c ERR log)` with no match | prints 0 but exits 1, script exits | `n=$(grep -c ERR log) \|\| [ "$?" -eq 1 ] \|\| die "grep failed"` (a bare `\|\| true` also hides a missing file) |
| `cmd \| while read l; do n=$((n+1)); done` | loop runs in a subshell, `n` stays 0 | `while read -r l; do ...; done < <(cmd)` or `shopt -s lastpipe` |
| `while read l` on a file without final newline | last line is dropped | `while IFS= read -r l \|\| [ -n "$l" ]` |

## Check scripts must fail closed

- The exit status of a process substitution is ignored: `while read -r f; do ...; done < <(grep -v '^#' list.txt)` with a missing `list.txt` runs zero iterations and succeeds under `set -euo pipefail`. An input check cannot catch a producer failing midway: write its output to a temp file with a checked status first, or capture the substitution's PID and `wait` on it (bash 4.4+).
- A missing or empty input file must fail the check, not pass it: `[ -s "$in" ] || die "missing input $in"` before the loop.
- Count what a loop really processed and compare with the expected number: `n=0; while IFS= read -r l; do ...; n=$((n + 1)); done < "$in"; [ "$n" -eq "$want" ] || die "checked $n of $want"`.
- A command whose non-zero code is part of the protocol needs it captured explicitly: `rc=0; flock -w 900 -E 75 9 || rc=$?`; plain `flock ...` under `set -e` exits the script with 75 before your handler runs.
- Avoid repeated `"${s#*"$m"}"` prefix stripping over long user strings in a loop; it is quadratic. Use `[[ $s =~ $re ]]` with `BASH_REMATCH`, or awk, and add a timing test with a 4,000-character input.

## Skeleton

```bash
#!/usr/bin/env bash
set -Eeuo pipefail
shopt -s inherit_errexit
die() { printf 'error: %s\n' "$*" >&2; exit 1; }
trap 'printf "failed at line %s, status %s\n" "$LINENO" "$?" >&2' ERR   # not $BASH_COMMAND: it can contain secrets
body=$(curl -fsS --max-time 20 "$URL") || die "download failed"
jq -e 'type=="array" and length>0 and all(.[]; .status=="succeeded")' <<<"$body" >/dev/null || die "missing, empty or unsuccessful result"
```

`set -E` makes the ERR trap fire inside functions and subshells too.

## Verify

- `bash -n script.sh` and `shellcheck script.sh` (SC2155 flags `local v=$(...)`).
- For each check: run once with good input (exit 0) and once with a forced failure (bad URL, empty file, failing stub on PATH in a temp dir); the script must exit non-zero and print which step failed.
- Grep for `| head`, `grep -c`, `((`, `local .*=\$(` and functions called after `if`/`||`.

Details, version notes and more traps: [background](references/background.md).
