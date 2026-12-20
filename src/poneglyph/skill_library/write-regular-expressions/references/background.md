# Write regular expressions: background

## Notes
Regex engines differ; test in the target environment. Online testers help but be careful with sensitive data.

## Result format
The regex with flavour noted, explanation of parts, and test table (input | expected | actual).

## Failure cases
- Pattern too complex: split into steps or use a parser.
- Slow on large input: check for backtracking, use atomic groups or RE2.
- Unicode issues: enable Unicode flags.

## Sources (checked 2026-12-18)
- Python documentation, re module (docs.python.org/3/library/re.html)
- MDN, regular expressions guide (developer.mozilla.org)
- RE2 syntax (github.com/google/re2/wiki/Syntax)
