---
name: set-grpc-deadlines-and-retries
description: "Use this when building or calling gRPC services. Covers always setting deadlines and propagating them, which status codes are retryable, the service config retry policy and hedging, idempotency, keepalive settings vs proxies, and max message sizes."
metadata:
  version: "1.0.1"
  tags: "grpc, deadlines, retries, service-config, status-codes, keepalive, protobuf"
  example-task: "Our gRPC calls have no deadline and hang forever when a downstream stalls; retries are done in a loop on any error. Fix deadlines and retry policy."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Set grpc deadlines and retries

## Decision table

| Situation | Do |
| --- | --- |
| Every client call | set a deadline; servers pass ctx deadline to downstream calls |
| Retry policy | service config retryPolicy with UNAVAILABLE (and RESOURCE_EXHAUSTED only with pushback), backoff, maxAttempts |
| Non-idempotent methods | do not auto-retry beyond transparent retries |
| Long-lived streams through LB | keepalive time above server minimum (default enforcement 5 min) to avoid GOAWAY too_many_pings |

## Commands and code

```json
{"methodConfig":[{"name":[{"service":"orders.v1.Orders","method":"GetOrder"}],
 "timeout":"2s",
 "retryPolicy":{"maxAttempts":3,"initialBackoff":"0.1s","maxBackoff":"1s","backoffMultiplier":2,
   "retryableStatusCodes":["UNAVAILABLE"]}}]}
// Go: ctx, cancel := context.WithTimeout(ctx, 2*time.Second); defer cancel()
```

## Pitfalls

- DEADLINE_EXCEEDED is usually not retryable inside the same overall deadline; retrying multiplies load.
- Default max receive message size is 4 MB; large payloads fail with RESOURCE_EXHAUSTED.
- Client keepalive pings more frequent than the server allows cause connection closes (ENHANCE_YOUR_CALM).
- L4 load balancers pin long-lived HTTP/2 connections to one backend; use client-side balancing or an L7 proxy.
