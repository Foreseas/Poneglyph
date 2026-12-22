---
name: validate-numeric-env-vars-in-shell-scripts
description: "use this when a Bash script, test runner or CI job reads numbers (timeouts, limits, thread counts) from environment variables or arguments and uses them in arithmetic or -lt/-gt comparisons, and you must prevent code injection via $(( )) and bypass via integer overflow. Not for general Bash style (see write-robust-bash-scripts)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "bash, shell-security, input-validation, ci, scripting"
  example-task: "Harden a runner that uses TIMEOUT and THREADS from the environment with a 10..120 s cap."
---
# Validate numeric environment variables in shell scripts

## When to use / not
- Use for any untrusted or user-set number in shell scripts.
- Not for full shell style guides (see write-robust-bash-scripts).

## Steps
1. Never put an unvalidated variable into $(( )): Bash evaluates array subscripts like a[$(cmd)] inside arithmetic, which executes commands.
2. Validate with an anchored, length-bounded regex before any use: [[ $T =~ ^[1-9][0-9]{0,3}$ ]] || { echo "bad T" >&2; exit 2; }.
3. Bounded length avoids values above the 64-bit limit, where [ "$T" -gt 120 ] fails with "integer expression expected" (rc 2) and an if silently treats it as false.
4. Only after regex validation, check range AND exit explicitly on failure: `(( T >= 10 && T <= 120 )) || { echo "T out of range" >&2; exit 2; }` (if you widen digit bounds toward 19 digits, also guard against 64-bit signed integer overflow!).
5. Use `set -u` to catch unset variables, and treat any comparison error explicitly rather than relying on `if` silently treating exit code 2 as false.
6. Pass validated values to subprocesses as arguments after --, and add tests with values like a[$(id)], 0, -1, 99999999999999999999.

## Pitfalls
- Regex ^[0-9]+$ without a length cap: overflow still bypasses limits.
- Leading zeros: 08 is invalid octal in $(( )); reject them or force base 10#$T.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
