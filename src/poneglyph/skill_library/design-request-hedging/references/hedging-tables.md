# Request-hedging decision tables and counterexamples

Companion to `design-request-hedging`. Numbers follow Dean & Barroso *The
Tail at Scale* (CACM 2013), gRPC Request Hedging, Cassandra Java driver
speculative execution, and Google SRE overload / cascading-failure guidance.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Speculative hedges / tied requests BEFORE failure; cancel losers; p95 delay; hedge throttle | **this skill** |
| Reactive retries AFTER failure; backoff; jitter; retry budgets; deadline helpers | `design-backoff-and-timeouts` |
| Idempotency-Key / request_id for safe POST replay | `design-idempotency-keys` |
| Per-client RPS admission / priority shedding | `design-rate-limits` |
| Closed / Open / Half-Open trip windows | `design-circuit-breakers` |

## Delay → load tradeoff (Tail at Scale)

| Policy | Extra load (approx.) | Tail effect | Notes |
| --- | --- | --- | --- |
| Hedge immediately (delay 0) | ~+100% per extra attempt | Strong | Usually too expensive |
| Hedge after ~p95 expected latency | ~+5% | Strong on outliers | Default starting point |
| BigTable hedge after 10 ms | +2% requests | p99.9 1800 ms → 74 ms (1000 keys) | Uncorrelated hiccups |
| Tied request + ~1 ms stagger | disk overhead <1% | median −16%, p99.9 ~−40% | Cross-cancel on start |
| No hedge | 0% | Full tail | Baseline |

Lab: 4–7.

## gRPC hedgingPolicy knobs

| Field | Role | Constraint |
| --- | --- | --- |
| `maxAttempts` | Cap in-flight copies incl. primary | Mandatory; values >5 → 5 |
| `hedgingDelay` | Wait before next copy | Optional; omit → all at once |
| `nonFatalStatusCodes` | Errors that short-cut next hedge | Fatal → cancel all, return error |
| Call deadline | Covers entire hedge chain | No per-hedge extension |
| After all hedges fail | No extra retries from hedging policy | Pair reactive retries carefully |

| Throttle / pushback | Behaviour |
| --- | --- |
| `retryThrottling.maxTokens` / `tokenRatio` | token_count starts at maxTokens; fail −1; success +tokenRatio |
| Hedge gate | Send hedge only if `token_count > max_tokens/2` |
| `grpc-retry-pushback-ms` ≥ 0 | Delay next hedge by that many ms |
| `grpc-retry-pushback-ms` negative / unparsable | Stop hedging this call |

Lab: 8–12, 14.

## Idempotency gate

| Operation | Hedge? | Why |
| --- | --- | --- |
| Idempotent read / safe GET | Yes | Duplicate response OK |
| Idempotent put with same key | Yes if server truly idempotent | Still prefer keys for HTTP POST |
| Non-idempotent POST/PATCH charge | No (unless Idempotency-Key) | Double side effect |
| Cassandra non-idempotent CQL | Never scheduled | Driver policy |
| Mutation with client timestamp / conditional | Case-by-case | Ordering hazards (Cassandra notes) |

Lab: 13.

## Overload kill-switch checklist

| Control | Action under overload |
| --- | --- |
| Shared hedge/retry budget | Deny new hedges when tokens ≤ max/2 |
| Server pushback | Honor stop / delay |
| Priority | Tag hedges lower than primaries |
| Layering | Hedge at **one** layer only for a call path |
| Correlated failure | Raise delay or disable; trip circuit |
| Overloaded don't retry | Bubble error; do not amplify |

Lab: 11–12, 15.

## Counterexamples

| Anti-pattern | What goes wrong | Fix |
| --- | --- | --- |
| Delay 0 everywhere | Sustained 2× traffic | p95 delay (lab 5) |
| Hedge non-idempotent write | Double charge | Gate / Idempotency-Key (lab 13) |
| No cancel on win | Wasted replica work | First-wins cancel (lab 2–3) |
| Hedge + retry ×3 at each hop | Up to 4³ attempts | One speculation layer + budget (lab 15) |
| Ignore pushback | Hammer overloaded backend | Stop on negative pushback (lab 12) |
| Per-attempt deadline reset | Chain outlives user SLA | One deadline for chain (lab 14) |
| Hedge during zone-wide outage | Load up, latency flat | Throttle + circuit |

## Observability

| Metric | Use |
| --- | --- |
| `hedge_fired_total` | Extra copies sent |
| `hedge_won_secondary_total` | Tail cuts that paid off |
| `hedge_cancelled_total` | Cancel-before-complete rate |
| `hedge_throttled_total` | Budget denials |
| `hedge_pushback_stop_total` | Server told stop |
| `extra_load_ratio` | hedges / primaries |
| p95 / p99 / p99.9 latency | Prove the point of the skill |

## Primary sources

| Source | URL |
| --- | --- |
| Dean & Barroso, The Tail at Scale | https://cacm.acm.org/research/the-tail-at-scale/ |
| gRPC Request Hedging | https://grpc.io/docs/guides/request-hedging/ |
| Cassandra Java driver speculative execution | https://apache.github.io/cassandra-java-driver/4.19.0/core/speculative_execution/ |
| Google SRE Handling Overload | https://sre.google/sre-book/handling-overload/ |
| Google SRE Cascading Failures | https://sre.google/sre-book/addressing-cascading-failures/ |
