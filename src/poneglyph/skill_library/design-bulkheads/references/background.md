# Design bulkheads: background

Longer explanation kept from the previous version of this skill (1.0.1). The SKILL.md rules take precedence where they differ.

Use when a process calls multiple remote dependencies (or exposes multiple
APIs/modes) and latency or failure in **one** path can exhaust shared
concurrency — threads, connection pools, file descriptors, memory held while
waiting — and take down **unrelated** healthy paths. Also when Little's Law
makes latency-driven concurrency spikes inevitable (same arrival rate × higher
latency ⇒ more in-flight), when timeouts alone cannot bound that spike (timeout
≫ healthy latency still multiplies concurrency), when a shared executor or
HTTP/DB pool is the blast radius, or when you need hard compartments so
critical consumers keep capacity while others shed. Inputs are the call graph
and which paths share pools today, healthy and timeout latencies, peak RPS per
path, overall process concurrency budget, whether callers can be interrupted
(thread isolation) or only counted (semaphore), and how retries/breakers are
already layered. Produce, per dependency or mode, an isolation strategy
(semaphore vs thread-pool), size and queue/wait policy, hard vs soft allocation
against a global budget, rejection/fallback behavior, interaction rules with
retries and breakers, and metrics for permitted / rejected / in-flight.

Timeouts, retries, jitter, and retry budgets are
`design-backoff-and-timeouts` — that skill owns *how long to wait* and *whether
to retry a permitted call*. Circuit breaker Closed/Open/Half-Open, trip
windows, and short-circuit without calling the dependency are
`design-circuit-breakers` — that skill owns *whether the attempt is allowed by
health state*. Per-client RPS/concurrency quotas and priority load shedding at
the edge are `design-rate-limits`. **This skill owns capacity isolation**: how
many calls may be **in flight** against each dependency or mode so one
compartment cannot starve the rest. Combine them; do not merge knobs.

## Knowledge that changes decisions

- **Bulkheads partition concurrency, not "health state".** Nygard (*Release
  It!*): ship bulkheads contain flooding to one compartment. Software: separate
  thread pools, semaphores, connection pools, queues, processes, or cells so
  exhaustion in one cannot claim resources needed elsewhere (Azure Bulkhead
  pattern; Netflix Hystrix Isolation). The circuit breaker decides *attempt or
  fail-fast from history*; the bulkhead decides *is there a free slot right
  now*. Lab 1–2, 17.
- **Little's Law is why timeouts are not enough.** Concurrency ≈ arrival rate ×
  latency. If healthy latency is 10 ms and timeout is 1 s, a dependency slowdown
  can multiply in-flight work ~100× before anything times out — enough to fill
  shared pools (AWS Builders' Library: *Using dependency isolation to contain
  concurrency overload*). Size bulkheads for the **latency-driven** case, not
  only for RPS spikes. Lab 6.
- **THREAD vs SEMAPHORE are different isolators.** Hystrix / Resilience4j:
  **Thread-pool bulkhead** runs the call on a dedicated pool (+ bounded queue);
  the caller can time out and walk away while the worker is still stuck (still
  need client timeouts that interrupt or cancel). **Semaphore bulkhead** limits
  concurrent callers on the **calling** thread — cheap, no context-switch cost,
  but parents stay blocked until the underlying call returns or times out; no
  walk-away. Prefer THREAD for untrusted/opaque network clients; SEMAPHORE for
  high-QPS low-latency trusted calls (Hystrix default THREAD for
  `HystrixCommand`). Lab 3–5, 7.
- **Size each bulkhead as a small fraction of overall capacity.** Hystrix
  Operations: pools/semaphores that are most of the Tomcat (or process) thread
  budget provide **no** protection. Netflix API historically: 40+ pools, often
  ~10 threads each. Sum of peak in-flight across bulkheads must leave headroom
  for the request thread, fallbacks, and unrelated work. Lab 8–9.
- **Reject when full — do not enlarge during the incident.** Hystrix Operations:
  when healthy-tuned pools reject or time out, increasing threads/queues/
  semaphores/timeouts DDoSes the recovering dependency and yourself. Shed via
  rejection and short-circuit; fix root cause; retune offline after peak data.
  Lab 10.
- **Hard vs soft allocation across APIs.** AWS: hard-split (e.g. 25+25 of 50)
  wastes capacity when mix shifts; soft-overbook (35+35 with global 50) lets one
  slow API steal too much; prefer simplest workable scheme, often **per-
  dependency bulkhead + optional global concurrency cap**, or priority classes
  that shed droppable work first (rate-limits skill owns priority shedding
  semantics). Lab 11–12.
- **Isolate modes, not only remote hosts.** Same dependency can be fast
  (cache hit) or slow (miss / vault); retries-with-backoff inflate local latency
  even when the remote is fine; list APIs that fan out N pages. Bound concurrency
  of the **expensive mode** so cheap modes keep serving (AWS cache-drawer vs
  vault; Lambda warm vs cold placement path). Lab 13.
- **Connection pools are bulkheads too.** Azure: per-service connection pools so
  a stuck Service A cannot exhaust the client's sockets for B and C. Same permit
  math as semaphores; configure max connections **per dependency**, not one
  global pool for all backends. Lab 14.
- **Layering order matters.** Hystrix flow: circuit open? → pool/semaphore full?
  → execute → record health. Polly guidance: place bulkhead **before** retry so
  rejections are not multiplied into more attempts. Distinct rejection errors
  must not burn retry budgets (`design-backoff-and-timeouts`). Breaker Open
  should fail before consuming a bulkhead slot when possible. Lab 15–16.
- **Platform bulkheads beat reinventing containers.** Azure: prefer AKS/Container
  Apps limits, API Management, Cosmos RU isolation; AWS Lambda
  reserved/provisioned concurrency isolates functions. Use in-process bulkheads
  when multiple dependencies share one process. Cell/process splits are the
  strongest bulkheads when operational cost is acceptable (Nygard physical
  redundancy; Azure cell-based note).
- **Partitioned stores create false-positive trade-offs.** One bulkhead over an
  opaque multi-partition dependency may reject calls that would have hit healthy
  partitions — still better than letting one hot partition exhaust **all**
  process concurrency (AWS). Prefer partition-aware keys when the client knows
  them; otherwise accept imprecision and monitor rejection vs dependency errors
  separately.
- **Shadow then enforce.** Deploy counters in permit-only / metrics-only mode,
  compare p50/p99 in-flight to limits, then enforce rejection (AWS operational
  visibility). Emit permitted, rejected, finished, and current in-flight per
  bulkhead name. Lab 18.
- **Measured lab (Python 3.13.5, the author's own, files not included):
  20/20** — shared cascade, per-dep isolation, reject/wait, thread-pool
  bounds, Little's Law, sizing fraction, no enlarge, hard/soft allocation,
  mode isolation, bulkhead-before-retry, metrics, fallback-on-reject.

## Method

1. Map blast radii: list dependencies and API modes that share executors,
   HTTP clients, or DB pools today. Mark critical vs droppable paths.
2. Pick isolator per edge: THREAD (untrusted network / need walk-away) or
   SEMAPHORE (trusted, low-latency, high QPS). Prefer separate **connection
   pools** even when using semaphore counting.
3. Size from Little's Law under **timeout** latency, not only healthy p50:
   `permits ≈ peak_RPS × timeout_seconds` is an upper danger bound; choose a
   much smaller operational cap that still clears peak healthy concurrency with
   headroom. Keep sum of caps ≪ process thread/fd budget.
4. Set queue/wait policy: Resilience4j `maxWaitDuration=0` (fail fast) vs short
   wait; ThreadPool `queueCapacity` small — large queues convert overload into
   delayed waste (AWS queue discussion). Prefer reject + fallback over deep
   queues.
5. Allocate across APIs: start hard per-dependency; add global cap if soft
   sharing is required; document which work is droppable under global pressure
   (`design-rate-limits` for priority shed).
6. Wire rejection to safe fallback (static/cached/queue-later) without a new
   unprotected network hop — same product rules as circuit-breaker fallbacks.
7. Compose: timeout on every remote call → bulkhead → circuit breaker → retry
   budget that **stops** on bulkhead-full and breaker-open. One breaker **and**
   one bulkhead **per** dependency key.
8. Observe: in-flight, rejections, wait time, pool queue depth; alert on
   sustained rejections and on approaching caps. Shadow-mode before enforce.
9. Prove in CI: shared-pool cascade vs isolated; reject-on-full; slow-A / healthy-B;
   do-not-enlarge; bulkhead-before-retry (this lab).
10. Retune offline after peaks — never by widening caps mid-incident.

## Failure modes

- **Shared pool / executor** — one latent dependency fills all workers; unrelated
  APIs queue or 503 (lab 1).
- **Semaphore without client timeout** — permits held until underlying hang ends;
  rejection starts but holders cannot walk away (Hystrix).
- **Oversized bulkhead** — cap ≈ whole process budget; isolation is theater
  (Hystrix Operations).
- **Enlarge during outage** — more threads/timeouts amplify load on recovering
  dependency (lab 10).
- **Retry on BulkheadFull** — rejection storm becomes retry storm (lab 15).
- **One global bulkhead for partitioned backend** — hot partition trips everyone
  including healthy partitions (AWS trade-off).
- **Deep unbounded queues** — memory and stale work; latency hides overload.
- **Fallback that calls another dependency without its own bulkhead** — moves
  the flood.
- **Hard allocation mismatch** — healthy API rejects while CPU idle because mix
  shifted (AWS); fix with measured retune or careful soft share + global cap.
- **Missing metrics** — cannot tell reject vs dependency error vs timeout.

## Application rules

- Prefer **design-bulkheads** when the bug is *shared capacity exhaustion from
  one dependency/mode*; prefer **design-circuit-breakers** when the bug is
  *continued attempts after known unhealthy*; prefer **design-rate-limits** when
  the bug is *one client or traffic class* consuming unfair share; prefer
  **design-backoff-and-timeouts** when the bug is *hang/retry amplification on
  already-permitted calls*.
- Never treat "we have a circuit breaker" as a concurrency cap — sliding windows
  are not permits (Resilience4j: use Bulkhead).
- Never treat per-client rate limits as per-dependency isolation — a polite
  client can still wedge the process on one slow backend.
- English identifiers and docs in repo skills; keep cross-links to sibling skill
  ids exact.

## References

Primary mechanisms, parameter tables, ownership matrix, and counterexamples:
`references/bulkhead-tables.md`.
