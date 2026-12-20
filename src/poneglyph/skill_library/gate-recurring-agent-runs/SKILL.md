---
name: gate-recurring-agent-runs
description: "use this when a scheduled job or recurring AI agent run is expensive and often finds nothing new: a cheap deterministic pre-check before any model call, silent exit on no change, back-off after repeated failures, and a per-run status file so a watchdog can tell 'ran and found nothing' from 'did not run'. Not for cron syntax."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "automation, scheduled-jobs, cost-control, ai-agents, heartbeat, polling"
  example-task: "An hourly agent summarises new issues but usually there are none; cut its cost without losing alerts."
---
# Gate recurring agent runs

## When to use / not
- Use for polling, monitoring and digest jobs that call LLMs or other paid APIs.
- Not for general job scheduling or retries in code (see run-scheduled-jobs-safely, design-backoff-and-timeouts).

## Steps
1. **Cheap gate first**: a small script fetches the input with a fixed request and compares it with the stored state (hash, last ID, timestamp). No model call happens before this.
2. **Zero delta → exit quietly**: write the status, send nothing.
3. **Delta → do the expensive work** only on the new items.
4. **Prevent concurrent duplicate runs & store state atomically**: acquire a lockfile or lease before processing so overlapping triggers cannot process the same change before state commits, and persist updated state atomically only after success.
5. **Back-off**: after N consecutive external failures (e.g. 3), double the interval up to a cap; reset after a success. Log the back-off.
6. **Status file every run** (timestamp, result: no-change / processed n / error, next run). A watchdog checks that the timestamp fits the schedule; a file that exists but is too old means the job stopped.
7. **Inbox check in the gate**: if the job also handles requests, the gate must look there too, or requests wait until the next real change.
8. **Never silence mandatory messages**: approvals, stop notices and errors are always sent.

## Pitfalls
- The gate uses the expensive tool itself, so nothing is saved.
- A heartbeat written by another process counts as proof of a run.
- Silent success and silent death look the same without a status file.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
