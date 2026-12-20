---
name: inspect-structured-run-logs
description: "use this when checking whether an automated run, job or AI pipeline really succeeded: reading structured log files such as JSON Lines for status fields, error counts and step results before reading raw text logs, confirming that individual steps such as external model calls actually returned valid results, and reporting only what the logs prove. Not for setting up logging."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "operations, logs, debugging, verification, json-lines, observability"
  example-task: "Check whether a nightly pipeline run that reported 'completed' actually produced valid results."
---
# Inspect structured run logs

## Steps
1. **Do not trust the top-level status alone**: "completed" or exit code 0 can hide failed sub-steps.
2. **Start with structured logs** (JSON Lines, status fields): list step name, status, error, counts, durations.
   - `jq -c '{step, status, error}' run.jsonl`
   - inspect all distinct status values first (`jq -r '.status' run.jsonl | sort | uniq -c`) so non-error states like `skipped`, `no_change`, `cached` or `running` are not miscounted as errors, then filter explicitly for error/failed statuses.
3. **Check each external call**: did it return content, or a refusal, timeout or empty result? Look for status fields per call.
4. **Compare counts**: expected steps vs executed steps; executed tests vs reported tests.
5. **Then read raw text logs/traces** for context on failures found; quote only relevant lines.
6. **Check timestamps** for gaps, timeouts and retries.
7. **Redact secrets** before sharing log excerpts (see redact-secrets-and-pii-in-logs).
8. **Report** with evidence: which fields were checked, what they show.

## Pitfalls
- Raw text logs can be huge and misleading; summaries can hide failures.
- Missing log files interpreted as success.
- Claims about tool behaviour without checking all relevant modes.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
