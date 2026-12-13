---
name: design-rate-limits
description: "Protect a service or API from abusive, buggy or oversized clients and from overload: choose per-client rate and concurrency limits, the counting algorithm, atomic distributed enforcement, partition keys, 429 and 503 responses with Retry-After and quota headers, priority load shedding and a dark-launched rollout. Use when one client floods an API, login or OTP endpoints need brute-force limits, or when reviewing nginx limit_req, Envoy, API gateway or Redis-based limiters. Gives the traps models usually miss: spoofable X-Forwarded-For keys, IPv6 per-address keys, fixed-window double bursts, non-atomic read-then-increment, app clocks instead of Redis TIME, nginx burst and nodelay semantics, concurrency slots leaked on client disconnect, limiter outages that take the API down."
metadata:
  version: "1.0.1"
  tags: "rate-limiting, rate-limiter, throttling, quota, api-quota, token-bucket, leaky-bucket, gcra, sliding-window, fixed-window, concurrency-limit, in-flight-limit, adaptive-concurrency, load-shedding, admission-control, overload-protection, abuse-protection, brute-force, noisy-neighbor, multi-tenant, fairness, 429, too-many-requests, ratelimit-headers, redis, api-gateway, x-forwarded-for, ipv6-prefix, redis-lua, nginx-limit-req, envoy, ratelimit-policy, brute-force"
  requires: "code-reading, test-execution"
  example-task: "One customer's runaway script keeps flooding our public API and slows it down for everyone; add per-key rate limits that don't break normal batch users."
  resources: "references/algorithm-math.md, references/background.md"
  status: "partial"
  verified-by: "IETF draft-ietf-httpapi-ratelimit-headers-12 read 2026-12-12; previous library text (Stripe limiter layers, GCRA); nginx and Envoy behaviour from general knowledge"
  not-checked: "nginx and Envoy documentation not re-read in this pass"
---

# Design rate limits

Inputs: who the clients are and how they authenticate, traffic per client
and endpoint, expensive endpoints, the proxy chain in front of the service,
the shared store available, and what a rejected client should do. Output:
limits per key and endpoint with numbers and reasons, algorithm, enforcement
point, response contract, load-shedding order, rollout plan, tests.

## Decision rules

- Separate knobs: per-client rate limit (fairness, abuse, tiers), per-client concurrency limit (slow or CPU-heavy endpoints), and a load shedder that acts on system state and drops low-priority work first. Do not merge them.
- Key choice: authenticated key or account first. For anonymous traffic, take the client IP from the right side of `X-Forwarded-For` after removing your known proxies; the leftmost value is client-controlled. Key IPv6 clients by prefix (for example /64), since one host can rotate through billions of addresses.
- Login, OTP and reset endpoints: limit per account and per source separately, plus a global ceiling; return the same response for unknown accounts.
- Algorithm: token bucket or GCRA with an explicit burst for request rates; sliding-window counter when you need per-window quotas. Fixed windows allow up to twice the limit across a boundary.
- Atomicity: read-then-increment from app code races; use one Redis Lua script or `INCR` with expiry in the same script, and take time from the store (`TIME`), not from app hosts with skewed clocks.
- nginx `limit_req`: `rate` is enforced per millisecond granularity; without `burst` excess requests are rejected immediately, with `burst` they queue and add latency unless `nodelay` is set; check `limit_req_status 429` (the default status is 503).
- Concurrency limits must release on every path including timeouts and client disconnects, or slots leak until the limit locks everyone out.
- Response: 429 with `Retry-After` for per-client limits, 503 with `Retry-After` for shedding; quota headers `RateLimit` and `RateLimit-Policy` (draft-ietf-httpapi-ratelimit-headers-12, still a draft) or documented vendor headers; jitter reset times so throttled clients do not return together.
- Limiter failure: fail open with alerting (a dead Redis must not reject all traffic), except for security limits such as login where you fail to a conservative local limit.
- Roll out in log-only mode first, compare would-be rejections against known good clients, then enforce gradually.

## Method

1. Inventory clients, endpoints and costs; pick keys and limits with numbers; worked math in [algorithm math](references/algorithm-math.md).
2. Choose algorithm and store; write the atomic script; decide the fail mode.
3. Define the response contract and client documentation.
4. Add the load-shedding priority order (critical, normal, batch, test traffic).
5. Dark-launch, then enforce; alert when known good clients are rejected.
6. Test: boundary bursts, concurrent increments from many hosts, spoofed headers, IPv6 rotation, disconnects releasing slots, store outage.

Background: [background](references/background.md).

## Boundaries

Client-side retries and throttling toward someone else's API: backoff and
timeouts skill. In-process isolation per dependency: bulkheads skill. Done
when limits are keyed correctly, enforced atomically, documented, and the
tests pass.
