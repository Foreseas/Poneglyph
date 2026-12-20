# Inspect structured run logs: background

## Notes
Structured logs allow reliable filtering and counting. Verification should include exit status, counts and per-step results.

## Result format
A run check table (step | status | errors | evidence) and a verdict (success / partial / failed) with supporting lines.

## Failure cases
- Logs missing: report as unknown, not success.
- Truncated logs: note and gather more.
- Conflicting statuses: investigate the step logs.

## Sources (checked 2026-12-18)
- Google SRE Book, monitoring distributed systems (sre.google/sre-book)
- jq manual (jqlang.github.io/jq/manual)
- General operational and practitioner experience
