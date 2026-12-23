---
name: implement-long-running-operations-api
description: "Use this when an HTTP request triggers work that takes longer than a client or proxy timeout (reports, imports, video processing, AI jobs). Covers 202 Accepted with a status resource, Location and Retry-After, job state machine, cancellation, result expiry, and webhook vs polling."
metadata:
  version: "1.0.1"
  tags: "long-running-operation, async-api, 202-accepted, job-status, polling, retry-after"
  example-task: "Generating a PDF report takes 3 minutes and our gateway cuts requests at 30s. Redesign the endpoint as an async job API."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Implement long running operations api

## Decision table

| Situation | Do |
| --- | --- |
| Start | POST /reports returns 202, Location: /operations/{id}, Retry-After: 5 |
| Status | GET operation returns state queued/running/succeeded/failed/cancelled + progress + result link |
| Done | result as separate resource with its own expiry; operation keeps a pointer |
| Cancel | POST /operations/{id}:cancel, best effort, state becomes cancelled when acknowledged |

## Commands and code

```json
HTTP/1.1 202 Accepted
Location: /operations/op_9f2
Retry-After: 5
{"id":"op_9f2","state":"running","progress":0.4,"createdAt":"2026-01-01T10:00:00Z"}
{"id":"op_9f2","state":"succeeded","result":{"href":"/reports/r_77","expiresAt":"..."}}
```

## Pitfalls

- Accept an idempotency key on the start call or retries start duplicate jobs.
- Persist job state outside the web process; in-memory job maps vanish on deploy.
- Workers must heartbeat; a crashed worker leaves jobs 'running' forever without a lease timeout.
- Authorize status, result and cancel requests by owner; operation ids are guessable if sequential.
