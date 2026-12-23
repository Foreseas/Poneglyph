---
name: implement-circuit-breakers-with-half-open-probes
description: "use this when a downstream dependency hangs or fails continuously and threatens to exhaust your service's thread pool/connections, and you need a 3-state circuit breaker (Closed -> Open -> Half-Open) with sliding failure windows, fast fail/fallback, and single-probe recovery. Not for one-off transient blips."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, resilience, circuit-breaker, distributed-systems, reliability, microservices"
  example-task: "Wrap a flaky third-party shipping-rate HTTP client in a 3-state circuit breaker that trips after 50% failures over 20 calls, fast-fails for 30 s, and probes recovery safely."
---
# Implement circuit breakers with half-open probes for flaky upstreams

## When to use / not
- Use around synchronous calls to non-critical or latency-sensitive downstream services whose slow failure could cascade into your own workers.
- Not a substitute for strict per-call timeouts (a circuit breaker without timeouts still lets threads hang forever) or for retrying idempotent one-off blips.

## Steps
1. **Pair with strict per-request timeouts FIRST:** a circuit breaker counts failures and timeouts — if calls hang for 5 minutes with no timeout, your thread pool dies before the breaker ever trips.
2. **Define the 3 states cleanly (`Closed`, `Open`, `Half-Open`):** start `Closed` (traffic flows); track a rolling window of recent calls (e.g. last 20-50 requests or 30 s) with a **minimum call threshold** so 1 failed call during low traffic does not trip the breaker.
3. **Count only dependency health failures (ignore client `4xx`):** trip from `Closed -> Open` on timeouts, connection errors, and `5xx` responses (NOT `400`/`404` business errors); while `Open` for `reset_timeout` (e.g. 15-60 s), **fail fast immediately** or return a graceful cached/degraded fallback.
4. **Limit `Half-Open` recovery probes to 1-3 concurrent requests:** after `reset_timeout` elapses, move to `Half-Open` and allow only a tiny controlled probe (1-3 calls) through — if the probe succeeds cleanly, close the breaker; if it fails, jump back to `Open` immediately.
5. **Emit state-transition metrics and alerts:** log and export a gauge for breaker state (`closed=0, half_open=1, open=2`) and short-circuited request count so on-call knows immediately when fallback mode is active.

## Pitfalls
- Tripping a circuit breaker on HTTP `404 Not Found` or `422 Validation Error` — a buggy client sending bad IDs then knocks out the dependency for all healthy users.
- Letting 500 concurrent requests flood through the instant `Half-Open` starts — re-crashes a barely recovering upstream immediately.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
