# Bulkhead decision tables and counterexamples

Companion to `design-bulkheads`. Numbers are lab defaults and illustrative
thresholds — confirm against measured RPS, latency, and process budgets.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Connect/TLS/read timeout; deadline propagation; jittered retries; retry budget | `design-backoff-and-timeouts` |
| Closed / Open / Half-Open; failure-rate trip; short-circuit; Half-Open probes | `design-circuit-breakers` |
| Per-client RPS / concurrency quota; priority load shedding; 429 fairness | `design-rate-limits` |
| Per-dependency / per-mode **in-flight** caps; semaphore vs thread-pool; reject-on-full | **this skill** |
| Connection-pool max per backend; queue depth per dependency | **this skill** (with Azure pool guidance) |

## THREAD vs SEMAPHORE

| Dimension | Thread-pool bulkhead | Semaphore bulkhead |
| --- | --- | --- |
| Where work runs | Dedicated pool workers | Calling thread |
| Concurrency bound | `maxThreadPoolSize` (+ `queueCapacity`) | `maxConcurrentCalls` |
| Caller walk-away | Yes (timeout on Future / interrupt) | No — caller blocked until call ends |
| Overhead | Context switch / queueing (Hystrix: often small vs network) | Minimal |
| Best for | Opaque network clients, untrusted libs | High-QPS, low-latency, trusted calls |
| Resilience4j | `ThreadPoolBulkhead` → `CompletionStage` | `Bulkhead` / `SemaphoreBulkhead` |
| Hystrix | `execution.isolation.strategy=THREAD` (default for Command) | `SEMAPHORE` |
| Lab | Cases 4–5, 7 | Cases 2–3, 7 |

## Key parameters

| Parameter | Typical source | Role | Pitfall |
| --- | --- | --- | --- |
| `maxConcurrentCalls` | Resilience4j Bulkhead (default 25) | Semaphore permits | Too large ≈ no isolation |
| `maxWaitDuration` | Resilience4j (default 0) | Block trying to enter | Long wait turns reject into latency pile-up |
| `maxThreadPoolSize` / `coreThreadPoolSize` | Resilience4j ThreadPoolBulkhead | Worker cap | Growing mid-incident |
| `queueCapacity` | Resilience4j (default 100) | Bounded queue before reject | Huge queues hide overload |
| `execution.isolation.semaphore.maxConcurrentRequests` | Hystrix (default 10) | Semaphore cap | Same sizing rules as pools |
| Pool threads per dependency | Hystrix Ops (~5–20, often 10) | THREAD isolation | Sum must be ≪ container threads |
| Reserved concurrency | AWS Lambda | Platform bulkhead per function | One noisy function without reserve starves account |

## Sizing sketch (Little's Law)

| Input | Example | Implication |
| --- | --- | --- |
| Peak healthy RPS to Payments | 100/s | |
| Healthy p99 latency | 20 ms | Healthy concurrency ≈ 2 |
| Client timeout | 1000 ms | Danger concurrency ≈ 100 if all wait full timeout |
| Process request threads | 200 | |
| Payments bulkhead | **8–15** permits (≪ 100, ≫ 2) | Saturates compartment; leaves room for Catalog |
| Catalog bulkhead | **8–15** | Independent |

Lab 6: same arrival, higher latency → more in-flight → reject without isolation of others when caps are per-dep (lab 2).

## Hard vs soft allocation

| Scheme | Example (global capacity 50) | Strength | Weakness |
| --- | --- | --- | --- |
| Hard split | A=25, B=25 | Predictable isolation | Rejects on A while B idle if mix shifts |
| Soft overbook | A=35, B=35, global=50 | Absorbs mix shift | Slow A can hold 35; B left with 15 |
| Per-dep + global | A≤20, B≤20, global≤50 | Simple + ceiling | Need two checks |
| Priority shed | Drop batch before live at 90% global | Protects critical | Semantics owned with `design-rate-limits` |

AWS Builders' Library prefers simplest scheme that works; add complexity only after proof. Lab 11–12.

## Composition order

| Layer (outer → inner) | On failure |
| --- | --- |
| Admission / per-client rate limit | 429; don't enter process work |
| Circuit breaker (optional early check) | Short-circuit; no bulkhead slot |
| **Bulkhead** | Reject `BulkheadFull`; no dependency call |
| Timeout + execute | Transport/timeout error |
| Record breaker stats | May Open |
| Retry budget | **Skip** retry on bulkhead-full and breaker-open |

Counterexample: retry-on-full multiplies rejections (lab 15). Correct: stop or fallback (lab 16).

## Modes that need their own compartment

| Mode | Why isolate | Source |
| --- | --- | --- |
| Cache hit vs miss / vault | Miss holds concurrency on slow path | AWS dependency isolation |
| Warm vs cold / placement | Cold path waits on another service | AWS Lambda worker-manager example |
| Check-like vs cash-like APIs | Different dependency sets | AWS bank analogy |
| Fan-out list (N pages) vs single get | Same host, N× concurrency | AWS modal behavior |
| Per tenant / cell | Noisy neighbor | Azure partitions; Nygard |

## Counterexamples

| Anti-pattern | What goes wrong | Fix |
| --- | --- | --- |
| One shared executor for all backends | Slow A sinks B | Per-dep bulkhead (lab 1→2) |
| Bulkhead size = container size | No containment | Small % of budget (lab 8) |
| Widen pool while red | Self-DDoS | Keep caps; shed (lab 10) |
| Only timeouts, no bulkhead | Concurrency × timeout/latency | Bulkhead (AWS; lab 6) |
| Retry BulkheadFull | Amplification | Distinct error; no retry (lab 15–16) |
| Fallback → second network without bulkhead | Flood moves | Own bulkhead+breaker |
| Single breaker **without** bulkhead | Fail-fast history≠in-flight cap | Add bulkhead |
| Per-client rate limit only | Polite clients still wedge on latency | Dependency bulkhead |

## Observability

| Metric | Use |
| --- | --- |
| `bulkhead_in_flight{name}` | Headroom; shadow tuning |
| `bulkhead_rejected_total{name}` | Saturation signal (≠ dependency 5xx) |
| `bulkhead_permitted_total{name}` | Throughput through compartment |
| `bulkhead_wait_seconds` | maxWaitDuration pressure |
| `thread_pool_queue_depth` | THREAD bulkhead backlog |
| Correlate with breaker state | Open vs full vs timeout |

Shadow (count only) → enforce. Lab 18.

## Primary sources

| Source | URL / cite |
| --- | --- |
| Netflix Hystrix How it Works (Isolation, THREAD/SEMAPHORE) | https://github.com/Netflix/Hystrix/wiki/How-it-Works |
| Netflix Hystrix Configuration / Operations | https://github.com/Netflix/Hystrix/wiki/Configuration · https://github.com/Netflix/Hystrix/wiki/Operations |
| Resilience4j Bulkhead | https://resilience4j.readme.io/docs/bulkhead |
| AWS Builders' Library — dependency isolation / concurrency overload | https://builder.aws.com/content/3EuxuD6bWtQ6gEp9FaKQfd3Z2AM/using-dependency-isolation-to-contain-concurrency-overload |
| AWS Builders' Library — timeouts, retries, jitter | https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter |
| Azure Bulkhead pattern | https://learn.microsoft.com/en-us/azure/architecture/patterns/bulkhead |
| Michael Nygard, *Release It!* — Bulkheads stability pattern | Book (Pragmatic Bookshelf) |
