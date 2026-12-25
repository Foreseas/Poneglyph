# Circuit breaker decision tables and counterexamples

Companion to `design-circuit-breakers`. Numbers below are lab defaults and
illustrative thresholds, not universal constants — confirm against dependency
latency and traffic.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Timeout covering connect+TLS+read; deadline propagation | `design-backoff-and-timeouts` |
| Whether to retry, attempt limit, full jitter, retry budget | `design-backoff-and-timeouts` |
| Closed / Open / Half-Open; short-circuit; probe limit | **this skill** |
| Failure-rate / slow-call-rate windows; record vs ignore | **this skill** |
| Per-client RPS / concurrency admission; priority shed | `design-rate-limits` |
| Thread-pool / semaphore bulkhead sizing | `design-bulkheads` |

## State transitions

| From | To | Trigger |
| --- | --- | --- |
| Closed | Open | After ≥ `minimumNumberOfCalls` in window: failure rate ≥ threshold **or** slow-call rate ≥ threshold |
| Open | Half-Open | `waitDurationInOpenState` elapsed (on next call, or automatic transition if enabled) |
| Half-Open | Closed | Probe successes ≥ `permittedNumberOfCallsInHalfOpenState` (and rates healthy) |
| Half-Open | Open | Any recorded probe failure / slow (lab); or rates still above threshold (Resilience4j) |
| * | Forced Open / Disabled | Ops override (Resilience4j `FORCED_OPEN` / `DISABLED`) |

Lab: cases 3, 7–9.

## Sliding window

| Type | Aggregates | Notes |
| --- | --- | --- |
| Count-based | Last N call outcomes | Resilience4j default; good when QPS is steady |
| Time-based | Calls in last N seconds | Better when traffic is bursty; empty windows need min-calls guard |

Do not trip until `minimumNumberOfCalls` is met (lab case 2: 4 failures, stays Closed).

## When to trip (record) vs ignore

| Signal | Typically | Rationale |
| --- | --- | --- |
| Connect failure, reset, DNS failure | Record | Dependency unreachable |
| Timeout / deadline exceeded | Record | Latent or stuck; also feeds slow-call thinking |
| HTTP 502 / 503 / 504 | Record | Upstream overload or unavailable |
| HTTP 429 with long Retry-After | Record or accelerated open | Overload; Azure "accelerated circuit breaking" |
| HTTP 400 / 404 business validation | **Ignore** | Client/input fault; must not open circuit |
| HTTP 401 / 403 authz | **Ignore** (usually) | Not dependency health; fix credentials/policy |
| Domain `BusinessError` / "invalid SKU" | **Ignore** | Lab 13–14 |
| Successful but slower than `slowCallDurationThreshold` | Count as **slow** | Open on slow-call rate before hard errors dominate (lab 11) |

Resilience4j: `ignoreExceptions` neither success nor failure; `recordExceptions` list means other exceptions count as success unless ignored.

## Interaction with retries and timeouts

| Situation | Correct behavior | Counterexample |
| --- | --- | --- |
| Breaker Open | Raise distinct short-circuit; **stop** retry loop | `retry_through_open` → 10 short-circuits, 0 dependency calls (lab 15) |
| Breaker Closed, transient 503 | Retry with jitter + budget (backoff skill) | Unlimited immediate retries |
| Breaker Half-Open | At most N probes; failures re-Open | Every instance retries full budget through probes |
| No client timeout | Breaker cannot observe completions; threads stick | "Breaker configured" but pools still saturate |

Lab 16: `stop_on_open` → 1 short-circuit then stop.

## Fallbacks

| Fallback | Often safe | Dangerous |
| --- | --- | --- |
| Static "unavailable" / empty list for non-critical UI | Yes | Masking hard errors on critical paths |
| Cached read with explicit staleness | Yes for display | Balances, FX, inventory sold-as-live |
| Queue write for later (async) | Yes if durable + idempotent | Silent drop without durability |
| Secondary region / replica | Yes with its **own** breaker | Unprotected fan-out cascade |
| Invented success for payments | Never | Money loss / double-charge confusion |

Lab 20: static fallback while Open adds zero dependency calls.

## Isolation and probe storms

| Pattern | Effect | Mitigation |
| --- | --- | --- |
| One breaker per dependency | Sick payments ≠ sick catalog (lab 17) | Key by dependency (+ shard if independent) |
| Local breaker × N instances, same wait | All flip Half-Open → N probes (lab 19: 5/5) | Jitter open-wait; shared state; single prober |
| Global breaker for all backends | Healthy deps blocked with sick ones | Split breakers |
| Widen pool while Open | More concurrent load on recovering dep | Hystrix Operations: do not; shed instead |

## Observability checklist

| Signal | Why |
| --- | --- |
| State transition events (Closed↔Open↔Half-Open) | Ops warning; Fowler monitoring |
| Short-circuit count | Should rise while Open; dependency call count flat (lab 4, 18) |
| Probe success / fail | Recovery health |
| Failure rate / slow-call rate in window | Tuning evidence |
| Manual force-open / force-close | Incident control |

## Worked counterexamples (lab)

1. **Naive hammer:** 20 calls to a hard-down dependency → 20 failures (case 1).
2. **With breaker:** after 5 failures, Open → further calls short-circuit with
   `call_count` unchanged (case 4).
3. **Retry anti-pattern:** 10 retries through Open → 10 short-circuits (case 15)
   vs stop-on-open → 1 (case 16).
4. **Business ignore:** 10× `BusinessError` → still Closed (case 13).
5. **Slow-call trip:** 4 slow successes, failure threshold 100% → still Open via
   slow-call rate (case 11).
6. **Probe storm:** 5 instances × same wait → 5 simultaneous Half-Open permits
   (case 19).

## Lab map (the author's own lab, 20/20, files not included)

| # | Claim |
| --- | --- |
| 1 | Naive always-call hammers failing dependency |
| 2 | Below minimum calls → stay Closed |
| 3 | Closed → Open on failure-rate threshold |
| 4 | Open fails fast; no dependency call |
| 5 | Mixed 50% failures trip |
| 6 | 20% failures stay Closed |
| 7 | Open → Half-Open after wait |
| 8 | Half-Open successes → Closed |
| 9 | Half-Open failure → Open |
| 10 | Half-Open probe slot limit |
| 11 | Slow calls trip slow-call threshold |
| 12 | Fast successes do not trip slow threshold |
| 13 | Ignored business errors do not trip |
| 14 | Transport errors trip while business ignored |
| 15 | Retry-through-open amplification |
| 16 | Stop-on-open bounds retries |
| 17 | Per-dependency isolation |
| 18 | Transitions + short-circuit observability |
| 19 | Multi-instance probe storm |
| 20 | Static fallback when Open |
