# Parse and transform JSON with jq: background

## Notes
jq '.[].field' outputs a stream of lines, while jq '[.[].field]' wraps them back into a valid JSON array.

## Result format
Exact jq command, sample input/output shape, quoting/null-safety checks and exit-code check (-e exits non-zero on false/null).

## Failure cases
- Filter returns null instead of erroring silently when a key typo occurs: add `-e` in CI scripts (note: `-e` sets exit status from the **last** output value—false/null exits 1, empty output exits 4) or validate keys explicitly.
- jq warns on mixed non-JSON log lines: pre-filter valid JSON lines or run jq -R 'fromjson? | select(type == "object")'.

## Sources (checked 2026-12-22)
- jq official manual (jqlang.github.io/jq/manual/)
- jq cookbook & JSON/NDJSON streaming recipes (jqlang.github.io/jq/manual/#streaming)
- Primary guidance reference: https://jqlang.org/manual/
