# Lint shell scripts with ShellCheck: background

## Notes
ShellCheck is static analysis; it does not run the script.

## Result format
Warning count per code before/after; list of justified disables.

## Failure cases
- SC1091 "not following": pass -x or source-path directive.
- Generated scripts: lint the generator template instead.

## Sources (checked 2026-12-21)
- ShellCheck wiki and checks list (shellcheck.net/wiki)
- POSIX Shell Command Language (pubs.opengroup.org)
- Primary guidance reference: https://github.com/koalaman/shellcheck/issues/3459
