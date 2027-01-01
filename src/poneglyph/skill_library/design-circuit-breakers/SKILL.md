---
name: design-circuit-breakers
description: "Stop cascading failure with a per-dependency finite-state circuit breaker (Closed/Open/Half-Open): trip on failure-rate and/or slow-call-rate over a count- or time-based sliding window once minimumNumberOfCalls is met; Open fail-fast short-circuits; after waitDurationInOpenState admit only permittedNumberOfCallsInHalfOpenState probes then Close or re-Open; classify recordExceptions vs ignoreExceptions (transport/5xx/timeouts trip; business/4xx do not); one breaker per dependency (bulkheads adjacent); never retry through Open (retry budgets in design-backoff-and-timeouts); prefer safe static/cached/secondary fallbacks; watch multi-instance Half-Open probe storms; emit state transitions and short-circuit counts. Prove with a Python lab (20/20): naive hammering, closed→open, open fail-fast, half-open close/re-open/probe limits, slow-call trip, ignored business errors, retry-through-open vs stop-on-open, per-dependency isolation, multi-instance probe storm."
metadata:
  version: "1.0.4"
  tags: "circuit-breaker, circuitbreakers, hystrix, resilience4j, cascading-failure, fail-fast, short-circuit, half-open, closed-open-half-open, failure-rate, failure-rate-threshold, slow-call-rate, slowCallRateThreshold, waitDurationInOpenState, permittedNumberOfCallsInHalfOpenState, recordExceptions, ignoreExceptions, bulkhead-adjacent, fallback, probe-storm, release-it, nygard, fowler-circuit-breaker, resilience, dependency-isolation"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Payments is timing out; our checkout keeps calling it (and retrying) until thread pools saturate and unrelated APIs die. Add a per-dependency circuit breaker that fails fast when open, probes carefully in half-open, ignores 4xx business errors, and stops retries when short-circuited."
  resources: "references/circuit-breaker-tables.md"
---

# Design circuit breakers

Use when a caller depends on a remote service, datastore, queue, or third-party
API that can fail or go latent long enough to exhaust the caller's threads,
connections, or timeouts and take down healthy paths (cascading failure). Also
when an incident shows retries and waiting-on-timeout as the amplifier, when a
dependency must be isolated so one bad host-group does not sink the process, or
when you need fail-fast plus a controlled recovery probe instead of endless
attempts. Inputs are the call graph and which dependency each edge hits, the
error and latency signals available, which errors are transport vs business,
whether a safe fallback exists, how many caller instances share fate, and how
retries/timeouts are already configured. Produce, per dependency, a breaker
with state machine parameters, trip/ignore classification, isolation key,
fallback policy, interaction rules with retries, and observability for
transitions and short-circuits.

Timeouts, retries, jitter, attempt limits, and retry budgets are
`design-backoff-and-timeouts` — that skill owns *how* to wait and whether to
retry a *permitted* call. This skill owns *whether the call is permitted at
all* (Closed / Open / Half-Open), trip windows, fail-fast short-circuit, probe
limits, and which outcomes count toward opening. Per-client rate and
concurrency admission and prioritized load shedding are `design-rate-limits`
(and a future load-shedding skill if deepened). Bulkheads / thread-pool or
semaphore isolation are `design-bulkheads` — that skill owns per-dependency
in-flight caps; this skill only mentions them as the companion isolator. SLO burn alerts are `design-slo-alerts`. Long-lived ops toggles / kill switches (human-flipped degrade) are `design-feature-flags` — a manual circuit breaker, not this FSM.

## Knowledge that changes decisions

- **Three states, not a boolean flag.** Closed routes calls and records
  outcomes; Open fails immediately without calling the dependency; Half-Open
  admits a limited number of probes to test recovery, then Closes on success
  or re-Opens on failure (Fowler Circuit Breaker bliki; Azure Circuit Breaker
  pattern; Resilience4j / Hystrix state machines). Lab 3–4, 7–10.
- **Open exists to release pressure, not to "give the dependency room" by
  widening pools.** When healthy-tuned pools reject, time out, or
  short-circuit, do **not** increase thread pools, queues, timeouts, or
  semaphores during the incident — that DDoS's the recovering dependency
  (Netflix Hystrix Operations wiki). Fix the root cause; let short-circuit and
  rejection shed load. Lab 4, 15–16.
- **Trip on failure rate and/or slow-call rate over a window, after a minimum
  sample.** Count-based or time-based sliding windows aggregate the last N
  calls or N seconds. `failureRateThreshold` (e.g. 50%) and
  `slowCallRateThreshold` with `slowCallDurationThreshold` open the circuit
  when enough calls are errors *or* too slow — latency is a first-class
  failure signal before the dependency is fully hard-down (Resilience4j
  CircuitBreaker docs; Fowler on frequency of errors). Require
  `minimumNumberOfCalls` so 1–2 errors cannot flap the breaker. Lab 2–3, 5–6,
  11–12.
- **Not every exception is a trip.** Record transport failures, timeouts,
  connection errors, and typically 5xx / "unavailable"; **ignore** business /
  validation / auth / expected 4xx so a spike of "invalid coupon" does not
  open the circuit (Fowler: not all errors should trip; Resilience4j
  `recordExceptions` / `ignoreExceptions` / predicates). Lab 13–14.
- **One breaker per dependency (or host-group / shard), not one global
  breaker.** Azure: merging independent providers into one breaker blocks
  healthy shards while still hammering sick ones. Hystrix isolation: separate
  command / pool per dependency so one latent client cannot saturate the
  whole process. Bulkhead (pool/semaphore) limits *concurrency*; the breaker
  limits *whether to attempt* — combine them, do not conflate (Resilience4j:
  sliding window is not a concurrency cap; use Bulkhead for that). Lab 17.
- **Half-Open must be capped — and fleets create probe storms.**
  `permittedNumberOfCallsInHalfOpenState` (Resilience4j) or Hystrix's single
  sleep-window trial prevents a recovering service from being flooded. When
  **many instances** share the same `waitDurationInOpenState` and flip
  Half-Open together, each admits probes → coordinated thundering herd on
  recovery. Mitigate with shared/centralized breaker state, jittered open
  waits, or a single probing instance. Lab 8–10, 19.
- **Do not retry through Open.** Azure: combine Retry with Circuit Breaker
  only if retries **stop** when the breaker indicates a non-transient fault
  (`CallNotPermitted` / short-circuit). Retry amplification across layers is
  owned by `design-backoff-and-timeouts`; the breaker must expose a distinct
  error so budgets do not spend tokens on calls that never leave the process.
  Lab 15–16 (10 short-circuits vs 1 when stopping on open).
- **Fallbacks are product decisions with safety bounds.** Fowler / Hystrix:
  static defaults, stale cache, or queue-for-later can keep UX alive; fallbacks
  that call another network dependency need their **own** breaker. Dangerous:
  serving stale **balances, prices, or authorization** as if live; silent
  success that drops money-moving intents. Prefer explicit degradation signals
  to the caller. Lab 20 (static fallback, zero extra dependency calls).
- **Shared vs local state is a split-brain trade.** Local (in-process) breakers
  are simple and fail closed per instance but disagree across the fleet
  (lab 19). Shared state (library registry, service mesh, sidecar, or
  datastore-backed status) coordinates Open/Half-Open but adds a dependency on
  the coordination path — protect that path from becoming a new cascade
  (Azure concurrency / multi-instance notes; AWS Step Functions / DynamoDB
  status-table pattern as one shared approach).
- **Modal behavior is real — test Half-Open.** AWS Builders' Library notes
  circuit breakers add modes that are hard to test and can delay recovery;
  token-bucket retry budgets degrade more smoothly for *retry* load. Use
  breakers when fail-fast isolation is required; always exercise Open and
  Half-Open in CI (this lab) and alert on state transitions (Fowler:
  monitoring is a first-class reason breakers exist). Lab 18.
- **Measured lab (Python 3.13.5, the author's own, files not included):
  20/20** — naive hammer, min-calls gate, closed→open, open fail-fast,
  threshold math, half-open close/re-open/probe limit, slow-call trip, ignore
  business errors, retry-through-open vs stop-on-open, per-dependency
  isolation, observability, multi-instance probe storm, static fallback.
  State transitions, what to record or ignore and the worked counterexamples
  are in [the decision tables](references/circuit-breaker-tables.md).

## Method

1. Map dependencies and isolation keys: service name, cluster, or shard that
   should fail independently. Reject a single process-wide breaker for
   unrelated backends.
2. Choose signals: which exceptions/status codes are `record` vs `ignore`;
   whether slow calls count (set `slowCallDurationThreshold` from healthy
   latency, often near p99 / p99.5 of the dependency when well — Hystrix
   tuning guidance). Pair with **timeouts** from the backoff skill so a call
   completes (success/fail/slow) instead of hanging forever outside the
   breaker.
3. Configure the window: count-based (last N calls) or time-based (last N
   seconds); `minimumNumberOfCalls`; `failureRateThreshold` and optional
   `slowCallRateThreshold`; `waitDurationInOpenState`;
   `permittedNumberOfCallsInHalfOpenState` (≥1, small).
4. Wire short-circuit errors to callers: do not retry on Open; propagate a
   distinct "dependency unavailable / do not retry" to upper layers; apply
   retry+jitter+budget only on Closed/Half-Open permitted attempts
   (`design-backoff-and-timeouts`).
5. Define fallback per use case: none (fail the request), static, cached with
   TTL/explicit staleness, queue-for-later (async), or secondary with its own
   breaker. Document unsafe fallbacks (money, authz) and ban them.
6. Decide state scope: local vs shared; if local, add jitter to open-wait or
   rate-limit Half-Open probes fleet-wide to prevent probe storms.
7. Add bulkhead/concurrency limits beside the breaker for latent calls that
   still occupy threads before they fail (Hystrix isolation) — owned as
   adjacent configuration, not a substitute for Open fail-fast.
8. Observe: metrics/logs for state transitions, short-circuit count, probe
   success/fail, failure rate, slow-call rate; alert on Open for critical
   dependencies; allow manual force-open / force-close for ops (Fowler,
   Resilience4j FORCED_OPEN / DISABLED).
9. Prove in CI: inject hard-down and high-latency dependencies; assert call
   counts drop to zero when Open; assert Half-Open probe caps; assert
   business errors do not trip; assert retries stop on short-circuit (lab
   shape).

## Failure modes

- Retrying on `CircuitOpen` / `CallNotPermitted` (retry storm with zero chance
  of success).
- One global breaker for many backends, or one breaker across all shards.
- Counting 4xx / business validation as failures → self-DoS on bad client
  input.
- Trip on raw error *count* without a rate + minimum sample → flap on low
  traffic.
- Half-Open with unlimited probes, or synchronized open-wait across a large
  fleet → recovery stampede.
- No timeout on the underlying client → threads stuck even while "Open" peers
  are fine; breaker never sees completions to compute rates.
- Widening pools/timeouts during Open instead of fixing the dependency
  (Hystrix Operations anti-pattern).
- Fallback that returns stale balances/permissions or that calls another
  unprotected dependency.
- Untested Half-Open path; no metrics on transitions → silent permanent Open
  or flap.
- Treating the breaker as a substitute for idempotency, deadlines, or rate
  limits.

## Application rules

1. **Permission before retry:** if the breaker is Open, return immediately;
   do not spend retry budget.
2. **Classify before count:** ignore expected business faults; record
   transport, timeout, and overload signals; optionally treat slow success as
   failure for rate purposes.
3. **Isolate by dependency key;** combine with a bulkhead for concurrency, but
   do not use pool size as the only "breaker."
4. **Cap Half-Open;** stagger or centralize probes across instances.
5. **Fail fast and shed** when Open; never "help" by raising limits mid-
   incident.
6. **Fallback only when safe and explicit;** money and authz require fail
   closed or durable queue, not silent stale reads.
7. **Emit and alert on state changes;** short-circuit count should rise when
   Open while dependency call count stays flat.
8. **Own the boundary with backoff:** this skill decides permit/deny; backoff
   owns timeout/retry/jitter/budget for permitted calls.

Done when: each critical dependency has an explicit breaker with documented
trip/ignore rules and isolation key; Open fails fast without calling through;
Half-Open probe limits are enforced and fleet probe storms are addressed;
retries stop on short-circuit; fallbacks are classified safe/unsafe; CI or lab
proves the state machine (20/20 shape); and dashboards show transitions and
short-circuits.

## Sources

- Martin Fowler: Circuit Breaker (bliki, 2014) —
  https://martinfowler.com/bliki/CircuitBreaker.html
- Michael Nygard, *Release It!* (pattern popularized; cited by Fowler)
- Resilience4j CircuitBreaker docs (states, windows, failure/slow-call rates,
  half-open, record/ignore) —
  https://resilience4j.readme.io/docs/circuitbreaker
- Netflix Hystrix Wiki: How it Works (circuit breaker flow, isolation) —
  https://github.com/Netflix/Hystrix/wiki/How-it-Works
- Netflix Hystrix Wiki: Operations (fail fast; do not widen pools when open) —
  https://github.com/Netflix/Hystrix/wiki/Operations
- Azure Architecture Center: Circuit Breaker pattern —
  https://learn.microsoft.com/en-us/azure/architecture/patterns/circuit-breaker
- AWS Prescriptive Guidance: Circuit breaker pattern —
  https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/circuit-breaker.html
- Amazon Builders' Library: Timeouts, retries, and backoff with jitter
  (modal-behavior caution vs retry budgets) —
  https://builder.aws.com/content/3EumjoZascWd1oZiEgL8ORlv3qE/timeouts-retries-and-backoff-with-jitter
- Local measurements, October 2026: the author's Python 3.13.5 lab
  (20/20, files not included); details in references.
