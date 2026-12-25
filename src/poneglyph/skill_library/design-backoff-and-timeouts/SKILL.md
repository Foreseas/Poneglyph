---
name: design-backoff-and-timeouts
description: "Use this when a client, poller, worker or SDK wrapper gets 429 or 503, times out, retries immediately, or overran a dependency during an outage; when choosing timeout values, attempt limits, Retry-After handling or a retry budget; or when retries stack across layers. Designs timeouts, retries, backoff with jitter, retry budgets and client-side throttling for calls to remote APIs, services or databases, so 429s, timeouts and outages are absorbed without retry storms. Gives the rules models usually miss: a shared rate limiter over all calls including retries, correct retry-budget math, Retry-After that pauses every worker and is never shortened, one retrying layer, per-cycle deadlines, and outage tests with a fake clock."
metadata:
  version: "1.1.2"
  tags: "retries, timeouts, backoff, jitter, retry-budget, deadline, rate-limit, 429, 503, overload, cascading-failure, resilience, distributed-systems, http-client, sdk, retry-amplification, client-side-throttling, retry-after, poller, polling, api-client, thundering-herd, shared-rate-limit"
  requires: "code-reading"
  example-task: "Our price poller calls an external API, gets frequent 429s and timeouts, and retries every error three times immediately; during an outage it overran the API. Design the new retry, throttling and timeout strategy with concrete values."
  resources: "references/retry-math.md, references/client-throttling.md"
  status: "verified"
  verified-by: "compared limiter, backoff, Retry-After, quota header and retry budget rules with gRPC proposal A6, the AWS SDK retry behaviour page, draft-ietf-httpapi-ratelimit-headers-12, RFC 9110 and the AWS articles on jitter and on timeouts, retries and backoff; ran the Retry-After parser and recalculated the formulas and budgets"
  sources-checked: "2026-12-25"
  basis: "gRPC retry design A6 (retryThrottling), AWS SDK retry behavior page (2026 standard mode), IETF draft-ietf-httpapi-ratelimit-headers-12, read 2026-12-12; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 16/20 without and 17/20 with the previous version"
  not-checked: "behaviour of specific HTTP client retry defaults beyond those named in the references"
---

# Design backoff and timeouts

Inputs: the dependency's documented rate limit and quota headers, its
latency percentiles, how many processes call it, which calls are idempotent,
the poll or request interval, and what the caller does with a stale or
missing result. Output per call site: limiter, timeouts, retry
classification, backoff, budget, outage behaviour, terminal error, tests.
Mark every number as an estimate when the limit or latency is unknown.

## Decision rules

- 429s are prevented, not retried away: put a token-bucket limiter in front of every call to the dependency, retries included, at about 80 percent of the documented limit. If several processes, pods or cron jobs call it, the limiter must be shared (Redis, one leader process, or limit/N with a fixed N); per-process limits multiply by the instance count.
- Cap concurrency too (a small in-flight limit such as 2 to 4); a rate limit alone still lets slow calls pile up.
- Exactly one layer retries. Turn off retries in the HTTP client or SDK (urllib3 `Retry`, axios-retry, AWS SDK `max_attempts`) or use only those, never both; a scheduler or queue must not re-enqueue a failed poll, the next cycle is the retry.
- Retry only idempotent calls (or ones with an idempotency key). Retry: connect errors, timeouts, 408, 429, 502, 503, 504. Do not retry: 400, 401, 403, 404, 422 and other request faults; alert on 401/403.
- Backoff: capped exponential with full jitter, `sleep = random(0, min(cap, base * 2^n))`, at most 3 attempts in total. Use a longer base for throttling than for transient errors (AWS SDK 2026 standard mode: 50 ms transient, 1000 ms throttling, cap 20 s).
- Retry-After: parse both delta-seconds and HTTP-date (RFC 9110). It pauses the limiter for the whole provider quota partition (same key or account), not only this request, and not unrelated tenants. If it exceeds the remaining cycle deadline, end the cycle and schedule the next poll no earlier than that time. A long value is never shortened: no call before the stated time even if it exceeds a sanity cap (for example 15 min); instead park the job until then, surface a terminal "throttled until T" result and alert. Cap only how long one process blocks in memory, never the earliest next call. Without the header, treat 429 as throttling: no retry in this cycle and halve the limiter rate for a few minutes.
- Read quota headers when present (`RateLimit`/`RateLimit-Policy` from draft-ietf-httpapi-ratelimit-headers-12, or vendor `X-RateLimit-*`) and slow down before the quota hits zero.
- Retry budget, stated with correct math: a plain bucket with capacity C allows a burst of C retries, so "at most 10 percent" is only true over the refill window. Prefer the gRPC rule (tokens start at max, qualifying failure -1, success +ratio, retry only while tokens > max/2) or a rolling counter (retries <= 10 percent of first attempts in the last 60 s, plus a small floor). Share it across workers like the limiter.
- Timeouts per attempt cover DNS, connect, TLS and the full body (for example connect 3 s, total 10 s, from p99.9 plus margin). A cycle has its own deadline shorter than the interval; never start a cycle while the previous one runs; check remaining time before each retry.
- Full outage: open a breaker or stretch the interval (double with jitter up to a cap, for example 15 min), probe with one request, ramp back up gradually; serve the last good value with its timestamp and a stale flag, and stop serving it past a hard age.
- Jitter the schedule itself (plus or minus 10 percent, random start offset) so many pollers do not fire on the same second.
- Name the terminal error the caller sees (budget exhausted, deadline exceeded, upstream throttled until T) and count it.

Formulas, amplification table and the deadline check:
[retry math](references/retry-math.md). Limiter and budget pseudocode,
Retry-After parsing, AWS and gRPC numbers:
[client throttling](references/client-throttling.md).

## Tests (fake clock, mock server)

- Total outage for 10 min: requests per minute stay at or below normal and then fall; no overlapping cycles.
- 429 with `Retry-After: 30` and with an HTTP-date: no worker, in any process, calls before then.
- 429 with `Retry-After: 7200`: the job parks until then, alerts once, and makes no earlier call.
- 429 without the header: no retry in the cycle, rate drops, recovers later.
- Two instances share the limiter: combined rate stays under the limit.
- Retry budget: after a burst of failures retries stop; prove the burst size matches the stated budget.
- Slow responses: the per-attempt timeout and cycle deadline fire; 400 or 401 produce exactly one call.
- Client library retries are off (count calls on the mock server).

## Boundaries

Server-side limits and 429 responses: rate limits skill. Breaker state
machines: circuit breakers skill. Hedging: request hedging skill.
Idempotency keys for writes: idempotency keys skill. Done when every call is
behind a shared limiter and one retry layer, waits are jittered, load during
an outage is bounded and the tests above pass.
