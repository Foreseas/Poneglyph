# Validate numeric environment variables in shell scripts: background

## Notes
Arithmetic contexts in Bash evaluate expressions recursively, so the variable value is code.

## Result format
List of validated variables, regex, range, test cases with expected exit codes.

## Failure cases
- Legit large values rejected: widen the digit count deliberately, keep it bounded.
- Script runs under sh not bash: [[ ]] fails; use case patterns.

## Sources (checked 2026-12-21)
- GNU Bash Reference Manual, Shell Arithmetic (gnu.org/software/bash/manual)
- ShellCheck wiki, SC2004 and arithmetic notes (shellcheck.net)
