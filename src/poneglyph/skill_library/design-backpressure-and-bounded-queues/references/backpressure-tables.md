# Backpressure and bounded-queue decision tables

Companion to `design-backpressure-and-bounded-queues`. Numbers follow Little's
Law, M/M/1 utilisation formulas, Reactive Streams demand rules, HTTP/2 flow
control (RFC 9113), CoDel / Facebook *Fail at Scale*, and Netflix
concurrency-limits VegasLimit.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Queue sizing from latency budget; demand/credit backpressure; CoDel / adaptive LIFO; Vegas-style window from RTT queueing | **this skill** |
| Per-client RPS / concurrency quotas; token bucket / GCRA; priority load shedding; 429 fairness | `design-rate-limits` |
| Per-dependency semaphore / thread-pool isolation so one path cannot starve others | `design-bulkheads` |
| Timeouts, retries, jitter, retry budgets | `design-backoff-and-timeouts` |
| Closed / Open / Half-Open trips | `design-circuit-breakers` |

## Little's Law and the knee

| Formula | Use |
| --- | --- |
| `L = λ × W` | Size workers / in-flight from rate and latency |
| `W = L / λ` | Infer hidden queue wait from measured concurrency |
| `W ≈ S / (1 − ρ)` (M/M/1) | Explain p99 cliff as utilisation → 1 |
| Target ρ ~ 0.60–0.70 | Latency-sensitive headroom (shape holds beyond M/M/1) |

| ρ | Approx wait multiplier on S |
| --- | --- |
| 0.50 | ~2× time in system (1× wait beyond S in simple models) |
| 0.70 | ~3.3× |
| 0.90 | ~10× |
| 0.95 | ~20× |

Lab: 1–4.

## Bound from latency budget

| Policy | Depth / behaviour | Result under sustained overload |
| --- | --- | --- |
| Unbounded queue | Grows as (λ − μ) × t | Wait → timeout; OOM; doomed work |
| `max_depth = μ × target_wait` | Reject or block when full | Wait capped ≈ target; fast fail |
| Bound ≫ budget (e.g. 10× too deep) | Accepts work that will miss SLA | Still "bounded" but useless |
| Queue-time deadline | Drop if sojourn > deadline | Protects even if depth momentarily high |

Lab: 5–7, 11.

## Demand and credit signals

| Mechanism | Signal | Rule |
| --- | --- | --- |
| Reactive Streams / JDK Flow | `Subscription.request(n)` | No `onNext` without demand; demand additive |
| TCP | Receiver window (rwnd) | Sender ≤ advertised window |
| HTTP/2 | `WINDOW_UPDATE` | Credit-based; DATA consumes; control frames do not |
| Bounded blocking channel | `put` blocks / `offer` fails | Producer slows or sheds |
| Open edge | 503 / reject + cancel | Cannot push back to arbitrary clients |

Lab: 8–10, 15.

## CoDel and adaptive LIFO (Facebook)

| Control | Behaviour |
| --- | --- |
| CoDel-style sojourn | If queue not empty for N ms → timeout M ms; else allow longer burst |
| Adaptive LIFO | FIFO when healthy; LIFO when queue forming |
| Together | Short deadlines + newest-first → higher deadline success |
| Classic CoDel (RFC 8289) | Control sojourn time vs target/interval, not byte length |

Lab: 11–13.

## Vegas-style adaptive limit (Netflix)

| Piece | Formula / rule |
| --- | --- |
| Queue estimate | `queue_use = limit × (1 − minRTT / sampleRTT)` |
| Increase | queue_use < α (typically max(3, 0.1×limit)) → limit += 1 (or α) |
| Decrease | queue_use > β (typically max(6, 0.2×limit)) or drop → limit shrinks |
| Role here | Adaptive **send/in-flight window** from queue delay |
| Not this skill | Fixed per-key token-bucket RPS (`design-rate-limits`) |

Lab: 14.

## Counterexamples

| Anti-pattern | What goes wrong | Fix |
| --- | --- | --- |
| Unbounded "spike absorber" | Standing queue / OOM | Bound from budget (lab 5–6) |
| Oversized bound | SLA-dead work accepted | Depth = rate × target wait (lab 7) |
| No demand in async handoff | Hidden unbounded buffer | `request(n)` / bounded channel (lab 8) |
| FIFO under overload | Serve abandoned requests | Adaptive LIFO + CoDel (lab 12–13) |
| One shared queue, many deps | Hot dep dominates | Add `design-bulkheads` |
| Retries on every reject | Amplification | Retry budget (`design-backoff-and-timeouts`) |

## Observability

| Metric | Use |
| --- | --- |
| `queue_depth` | Instant occupancy |
| `queue_wait_seconds` | Separate from service time |
| `reject_on_full_total` | Bound hits |
| `codel_drop_total` | Sojourn deadline drops |
| `lifo_mode` | Adaptive discipline active |
| `vegas_limit` / `queue_use` | Adaptive window |
| `producer_block_seconds` | Closed-pipeline backpressure |

## Primary sources

| Source | URL |
| --- | --- |
| Little's Law (overview / application) | https://blog.danslimmon.com/2022/06/07/using-littles-law-to-scale-applications/ |
| Queueing theory for SREs (knee) | https://cloudandsre.com/blog/queueing-theory-for-sres/ |
| Reactive Streams | https://www.reactive-streams.org/ |
| Reactive Streams JVM README | https://github.com/reactive-streams/reactive-streams-jvm |
| RFC 9113 HTTP/2 flow control | https://www.rfc-editor.org/rfc/rfc9113.html |
| Maurer, Fail at Scale (CACM) | https://cacm.acm.org/practice/fail-at-scale/ |
| Fail at Scale (ACM Queue) | https://queue.acm.org/detail.cfm?id=2839461 |
| CoDel (Nichols & Jacobson / RFC 8289) | https://www.rfc-editor.org/rfc/rfc8289 |
| Netflix concurrency-limits | https://github.com/Netflix/concurrency-limits |
| Netflix Performance under Load | https://netflixtechblog.medium.com/performance-under-load-3e6fa9a60581 |
