# Parse command-line arguments with argparse: background

## Notes
argparse generates --help and usage text from the definitions.

## Result format
--help output, example invocations, exit code table.

## Failure cases
- Unknown arguments from wrappers: pass `allow_abbrev=False` to `ArgumentParser` so unknown long flags aren't accidentally prefix-matched to known options, and use `parse_known_args()`.
- Option looks like negative number: use -- separator.

## Sources (checked 2026-12-21)
- Python docs, argparse (docs.python.org/3/library/argparse.html)
- POSIX Utility Syntax Guidelines (pubs.opengroup.org)
