---
name: design-backpressure-and-bounded-queues
description: "Keep producer-consumer pipelines stable with flow control and bounded queues: size depth from Little's Law (L=λW) and latency budget (max_depth≈service_rate×target_latency); respect the utilisation knee W≈S/(1−ρ) so queues explode near ρ→1; prefer demand signaling (Reactive Streams request(n)), credit windows (TCP rwnd / HTTP/2 WINDOW_UPDATE), or blocking bounded channels over unbounded buffers; under standing queues use CoDel-style queue-time deadlines and adaptive LIFO (Facebook Fail at Scale); adapt in-flight limits from RTT gradient like Netflix VegasLimit (queue_use=limit×(1−minRTT/sampleRTT)). Distinct from per-client RPS/priority shedding (design-rate-limits) and per-dependency isolation pools (design-bulkheads): this skill owns queue sizing, demand/credit backpressure, and queue-delay management between producer and consumer. Prove with a Python lab: Little's Law, knee growth, bounded reject vs unbounded doom, demand gate, Vegas adjust, CoDel timeout, adaptive LIFO, credit window."
metadata:
  version: "1.0.3"
  tags: "backpressure, bounded-queues, bounded-queue, little's-law, littles-law, utilisation-knee, utilization-knee, queueing-theory, queue-depth, queue-time-deadline, reactive-streams, request(n), demand-signaling, flow-control, tcp-window, http-2-window_update, CoDel, controlled-delay, adaptive-lifo, netflix-concurrency-limits, VegasLimit, AIMD, standing-queue, bufferbloat, producer-consumer, bounded-channel"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our worker queue grew to tens of thousands under a sustained producer spike; callers timed out on work that had already waited longer than the SLA. Bound the queue from the latency budget, signal demand or reject when full, apply CoDel-style queue-time deadlines with adaptive LIFO under load, and keep p99 wait bounded."
  resources: "references/backpressure-tables.md"
---

# Design backpressure and bounded queues

Use when a **producer can outrun a consumer** (async workers, RPC servers,
stream processors, thread-pool queues, message pipelines) and latency or
memory blows up because work sits in an **unbounded or oversized queue**.
Inputs are arrival rate λ, service time S, target end-to-end or queue-wait
latency, whether the producer is controllable (same process / closed pipeline)
or open (internet clients), and which signals exist (block, demand credit,
429/503, cancel). Produce: a **bound** (depth or in-flight) derived from the
latency budget, a **backpressure mechanism** (demand `request(n)`, credit
window, blocking put, or adaptive concurrency), a **standing-queue policy**
(CoDel-style sojourn timeout, adaptive LIFO), rejection/cancel behaviour at
open boundaries, and tests that prove wait stays bounded under overload.

**Cross-skill ownership.** Per-client token-bucket / GCRA RPS quotas, multi-
tenant fairness, and **priority load shedding** at the edge are
`design-rate-limits`. Partitioning concurrency into per-dependency semaphore
or thread-pool **bulkheads** so one slow dependency cannot starve others is
`design-bulkheads`. Timeouts, retries, jitter, and retry budgets are
`design-backoff-and-timeouts`. Circuit Open/Half-Open trips are
`design-circuit-breakers`. **This skill owns flow control between producer
and consumer and the sizing/management of the queues that mediate them**
(Little's Law, utilisation knee, bounded depth, demand/credit signaling,
CoDel / adaptive LIFO, Vegas-style in-flight adaptation from queue delay).
Combine them; do not merge knobs.

## Knowledge that changes decisions

- **Little's Law sizes everything.** For a stable system, average in-flight
  `L = λ × W` (Little, 1961; standard queueing texts). Given 500 req/s and
  200 ms in-system time you need ~100 concurrent slots; fewer and the queue
  grows without bound. Rearranged: if you see L=50 at λ=100/s then W=500 ms
  even when service time is 50 ms — most delay is waiting. Lab 1–2.
- **The utilisation knee is hyperbolic.** For M/M/1, `W ≈ S / (1 − ρ)`. At
  ρ=0.5 wait ~1×S; at 0.9 ~9×S; at 0.95 ~19×S. Latency tracks **remaining
  headroom**, not linear load — systems look fine for weeks then cliff.
  Target roughly 60–70% on the saturating resource for latency-sensitive
  work. Lab 3–4.
- **Every queue needs a bound from the latency budget.**
  `max_depth ≈ service_rate × target_queue_latency`. Serving 500/s with a
  2 s queue budget → depth ~1000, then **reject** (or cancel expired work).
  An unbounded queue under sustained overload turns fast 503s into slow
  timeouts on already-dead work (doomed queue: depth/λ ≫ caller timeout).
  Lab 5–7.
- **Backpressure vs shedding at the boundary.** In a **closed** pipeline you
  control, propagate "slow down": Reactive Streams `Subscription.request(n)`
  (no `onNext` until demand), TCP receive window, HTTP/2 `WINDOW_UPDATE`
  credit (RFC 9113), blocking bounded channels. At an **open** internet
  boundary you cannot ask a million browsers to wait — shed immediately and
  cancel work past its queue-time deadline. Lab 8–10, 15.
- **Reactive Streams demand is explicit backpressure.** Subscriber signals
  how many elements it can take; Publisher must not exceed outstanding
  demand (Reactive Streams JVM spec / `java.util.concurrent.Flow`).
  Requesting 1 always is stop-and-wait; request a batch up to buffer
  capacity. Lab 8–9.
- **Credit windows are the network analogue.** TCP rwnd and HTTP/2 stream/
  connection windows are receiver-advertised credits; only DATA consumes
  HTTP/2 windows; sender must not exceed. Stale or tiny windows throttle
  throughput (flow control, not congestion control). Lab 10.
- **CoDel + adaptive LIFO tame standing queues.** Facebook (*Fail at
  Scale*, ACM Queue / CACM): if the queue has not been empty for N ms, cap
  sojourn timeout to M ms (CoDel variant); under load switch FIFO→**LIFO**
  so fresh requests meet the short deadline. Pair them: CoDel keeps depth
  small, LIFO maximises deadline hit rate. Original CoDel (Nichols &
  Jacobson; RFC 8289) controls sojourn time, not byte length. Lab 11–13.
- **Vegas-style adaptive in-flight limits detect queueing from RTT.**
  Netflix concurrency-limits `VegasLimit`: estimate
  `queue_use = limit × (1 − minRTT / sampleRTT)`; grow when queue_use <
  α (~max(3, 10% of limit)), shrink when > β (~max(6, 20% of limit)) or on
  drop — TCP Vegas congestion control applied to RPC concurrency. This is
  **flow control / adaptive window**, not a token-bucket RPS quota (that
  stays with `design-rate-limits`). Lab 14.
- **Measured lab (Python 3, the author's own, files not included): 27/27** — Little's Law, knee, bound vs unbounded, demand gate, credit window, CoDel, adaptive LIFO, Vegas adjust.

## Method

1. Measure λ, service time S, and current queue wait separately from service
   time. Identify the resource that saturates first (threads, connections,
   GPU memory, lock) — the knee belongs to that resource.
2. Compute required concurrency from Little's Law; add headroom for the
   utilisation target (~60–70% latency-sensitive).
3. Set `max_depth` (or max in-flight) from `service_rate × target_queue_wait`.
   Refuse or block beyond it; never ship an unbounded in-process queue on
   a latency path.
4. Choose the signal: **demand/credit** or blocking put inside a closed
   pipeline; **fast reject + cancel-by-deadline** at open edges.
5. Under sustained queueing, enable **CoDel-style sojourn timeouts** and
   consider **adaptive LIFO** so new work beats already-expired FIFO head.
6. Optionally run a **Vegas/AIMD in-flight limiter** that shrinks the window
   when sample RTT rises above minRTT (queue forming).
7. Instrument: queue depth, queue wait, reject/drop counts, sojourn timeout
   drops, LIFO vs FIFO mode, estimated queue_use, producer block time.
8. Prove with this lab's scenarios before enabling in production.
9. Keep per-client RPS/priority shedding and per-dependency bulkheads as
   separate layers — do not overload one knob.

## Failure modes

- **Unbounded queue "to absorb spikes"** under sustained overload — OOM or
  timeouts on worthless work (lab 5–6).
- **Bound far larger than latency budget** — queue still holds requests that
  will miss SLA (lab 7).
- **No demand/credit in a closed async pipeline** — implicit unbounded
  buffer between threads (lab 8).
- **FIFO-only under overload** — server burns CPU on requests the client
  already abandoned (lab 12–13).
- **No queue-time deadline** — standing queue / bufferbloat; throughput flat,
  latency high (lab 11).
- **Static in-flight limit far above capacity** — same as unbounded; static
  limit far below — under-utilisation. Prefer adaptive window (lab 14).
- **Treating backpressure as a substitute for bulkheads** — one shared
  bounded queue still lets a hot dependency dominate; isolate with
  `design-bulkheads`.
- **Treating queue bounds as per-client rate limits** — fairness/abuse is
  `design-rate-limits`; this skill caps **system queue delay**.
- **Retrying rejected/over-queue work without budget** — amplification;
  use `design-backoff-and-timeouts`.

## Application rules

- Prefer **design-backpressure-and-bounded-queues** when the bug is *queue
  growth, standing delay, or missing producer↔consumer flow control*.
- Prefer **design-rate-limits** when the bug is *one client or class exceeding
  RPS/concurrency quota or needing priority shedding*.
- Prefer **design-bulkheads** when the bug is *one dependency exhausting a
  shared pool and starving other paths*.
- Prefer **design-backoff-and-timeouts** when the bug is *when/how to retry
  after failure*.
- Prefer **design-circuit-breakers** when the bug is *tripping a dependency
  after sustained errors/slowness*.
- English identifiers and docs in repo skills; keep cross-links to sibling
  skill ids exact.

## Aliases and tags

backpressure, bounded queues, Little's Law, utilisation knee, queue depth,
Reactive Streams request(n), demand signaling, flow control, TCP window,
HTTP/2 WINDOW_UPDATE, CoDel, adaptive LIFO, VegasLimit, Netflix
concurrency-limits, standing queue, producer-consumer.

## References

Primary mechanisms, ownership tables, and counterexamples:
`references/backpressure-tables.md`.
