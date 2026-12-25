---
name: design-request-hedging
description: "Cut tail latency with speculative duplicate requests BEFORE failure: send primary, then hedge after ~p95 expected latency (~5% extra load); first success wins and cancels losers; tied requests enqueue on two servers with cross-cancellation (~1ms delay). Distinct from reactive retries (design-backoff-and-timeouts), admission/priority shedding (design-rate-limits), circuit trips (design-circuit-breakers), and Idempotency-Key for safe POST replay (design-idempotency-keys). Gate hedges to idempotent ops; share retry/hedge budgets and server pushback so hedges do not amplify overload (gRPC maxAttempts≤5, hedgingDelay, retryThrottling token_count>max_tokens/2; Cassandra ConstantSpeculativeExecutionPolicy). Prove with a Python lab: p95-delay load cap, first-wins cancel, non-idempotent block, throttle under failure storm, deadline over hedge chain, tied-request cancel window."
metadata:
  version: "1.0.3"
  tags: "request-hedging, hedged-requests, hedging, speculative-execution, speculative-retry, tied-requests, tail-latency, tail-at-scale, dean-barroso, grpc-hedging, hedgingDelay, maxAttempts, nonFatalStatusCodes, retryThrottling, cassandra-speculative, ConstantSpeculativeExecutionPolicy, hedge-budget, cancel-losers, p95-hedge, first-wins, cross-cancellation, latency-tail, replica-hedge"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "p99.9 read latency spikes when one replica is slow under GC; add hedged reads that fire a secondary after p95 expected latency, cancel losers on first success, refuse hedges on non-idempotent writes, and throttle hedges when the retry token bucket is half empty."
  resources: "references/hedging-tables.md"
---

# Design request hedging

Use when **tail latency** (p99 / p99.9) is dominated by uncorrelated replica
hiccups and you can send a **speculative duplicate before failure**: hedged
requests (primary now, secondary after a delay), tied requests (enqueue on two
servers with cross-cancellation), or client policies like gRPC `hedgingPolicy`
and Cassandra speculative execution. Inputs are which ops are idempotent and
safe to duplicate, replica fan-out, measured healthy latency percentiles,
retry/hedge budget shared with reactive retries, deadline coverage, and whether
cancellation propagates. Produce: hedge delay (~p95), max attempts, idempotency
gate, cancel-on-first-win, throttle / pushback kill-switch, and tests that prove
extra load stays modest — not reactive backoff math, admission limits, or
circuit Open/Half-Open trips.

**Cross-skill ownership.** Reactive retries after failure, exponential backoff,
jitter, attempt budgets, and deadline *propagation helpers* are
`design-backoff-and-timeouts`. Minting an Idempotency-Key so non-idempotent
POST/PATCH can be safely replayed (including under hedges) is
`design-idempotency-keys`. Per-client admission control and priority load
shedding are `design-rate-limits`. Closed / Open / Half-Open trip windows on
error or slow-call rates are `design-circuit-breakers`. **This skill owns
speculative hedges and tied requests issued BEFORE failure to cut tail
latency**, plus the knobs that keep that speculation from becoming an overload
amplifier (delay gate, attempt cap, throttle, pushback, idempotency gate).
Combine them; do not merge knobs.

## Knowledge that changes decisions

- **Hedged requests beat waiting on the slow replica.** Client sends the
  primary to the preferred replica, then a secondary after a brief delay; the
  first response wins and outstanding copies are cancelled (Dean & Barroso,
  *The Tail at Scale*, CACM 2013). Lab 1–3.
- **Defer the hedge to ~p95 expected latency.** That caps extra load at roughly
  5% while still cutting the tail. BigTable benchmark: hedge after 10 ms →
  p99.9 for 1000 keys from 1800 ms → 74 ms with only +2% requests. Lab 4–5.
- **Tied requests shrink the double-execution window.** Enqueue on two servers
  tagged with each other; when one begins execution it cancels the counterpart.
  Insert ~1 ms (≈2× network RTT) between sends so empty queues do not both
  start. BigTable disk reads: median −16%, p99.9 ~−40%, disk overhead <1%.
  Lab 6–7.
- **Works when variability is uncorrelated across replicas.** Shared global
  outages (network partition of a whole zone, correlated GC across a
  deployment) make hedges amplify load without helping — pair with throttle and
  circuit breakers. Prefer lower-priority hedges so primaries keep queue
  preference.
- **gRPC hedgingPolicy knobs.** `maxAttempts` (capped at 5), `hedgingDelay`,
  `nonFatalStatusCodes`. First success cancels outstanding; fatal status
  cancels all; non-fatal short-cuts the next hedge. Deadline covers the entire
  hedge chain; after all hedges fail there are **no** extra reactive retries
  from the hedging policy alone. Lab 8–10, 14.
- **Throttle hedges under failure storms.** gRPC `retryThrottling`: hedges only
  if `token_count > max_tokens/2`; failed non-fatal / pushback decrements,
  success increments by `tokenRatio`. Server `grpc-retry-pushback-ms` negative
  or unparsable → stop hedging. Lab 11–12.
- **Idempotent only.** Cassandra `ConstantSpeculativeExecutionPolicy` never
  schedules speculative executions for non-idempotent queries; share one query
  plan so each node is used at most once; tune delay from healthy p99.9. Lab
  13.
- **Hedges amplify overload if unchecked.** Google SRE: retry/hedge budgets,
  overloaded-don't-retry, avoid multi-layer amplification (product of attempts
  across frontend × backend × DB). One hedge layer + shared budget; do not also
  blindly retry at every hop. Lab 11, 15.
- **Measured lab (Python 3.13.5, the author's own, files not included):
  17/17** — p95 load cap, first-wins cancel, tied cancel window,
  non-idempotent block, throttle, deadline, pushback, attempt cap.

## Method

1. Confirm the op is **idempotent** (or wrapped with
   `design-idempotency-keys`). Refuse hedges on bare non-idempotent mutations.
2. Measure healthy latency (p50 / p95 / p99 / p99.9) on the target RPC class.
3. Set **hedgingDelay ≈ p95** (or Cassandra delay ≈ healthy p99.9). Start
   conservative; watch extra-request rate.
4. Cap **maxAttempts ≤ 5** (gRPC hard cap). Prefer 2–3 for most reads.
5. Wire **first-wins cancel** (client cancel RPC; tied cross-cancel on
   start-of-execution). Propagate cancellation down the stack when the
   protocol allows.
6. Attach hedges to a **shared retry/hedge token bucket** (gRPC-style
   `max_tokens`, threshold `max_tokens/2`). Honor server pushback.
7. Ensure the **call deadline covers the whole hedge chain**; do not extend
   deadline per hedge attempt.
8. Mark hedges **lower priority** than primaries when the server supports
   differentiated queues.
9. Observe: hedge fire rate, cancel-before-start rate, winner primary vs
   secondary, extra load %, p99/p99.9 before/after, throttle denials, pushback
   stops.
10. Prove in CI with this lab's scenarios before enabling in production.
11. Disable or raise delay under cluster-wide overload; do not hedge at every
    layer of the same call path.

## Failure modes

- **Hedge delay = 0 / simultaneous fan-out** — every call doubles (or N×)
  load; latency wins, capacity loses (lab 5 contrast).
- **Hedging non-idempotent writes** — double charge / double insert (lab 13).
- **No cancel on first win** — wasted capacity; tied window without cancel
  approaches 2× work (lab 2–3, 6).
- **No throttle under error storm** — hedges multiply failed traffic into
  cascading overload (lab 11; SRE).
- **Ignoring pushback / negative grpc-retry-pushback-ms** — keep hammering an
  overloaded backend (lab 12).
- **Deadline per attempt instead of whole chain** — hedges outlive the user
  budget; zombie work (lab 14).
- **Hedge + retry at every layer** — multiplicative amplification (SRE
  cascading failures).
- **Correlated replica failures** — hedges hit the same slow path; only load
  grows.
- **Treating hedges as a substitute for Idempotency-Key** — transport
  speculation does not make POST safe; use `design-idempotency-keys`.
- **Confusing hedges with reactive retries** — waiting for failure then
  backing off is `design-backoff-and-timeouts`; this skill fires *before*
  failure.

## Application rules

- Prefer **design-request-hedging** when the bug is *slow p99/p99.9 from
  uncorrelated replica hiccups* and duplicates before failure are safe.
- Prefer **design-backoff-and-timeouts** when the bug is *when/how often to
  retry after an error or timeout*.
- Prefer **design-idempotency-keys** when the bug is *POST/PATCH side effects
  under retry or hedge*.
- Prefer **design-rate-limits** when the bug is *admission / priority shedding
  under overload*.
- Prefer **design-circuit-breakers** when the bug is *tripping a dependency
  Closed→Open after sustained errors/slowness*.
- English identifiers and docs in repo skills; keep cross-links to sibling
  skill ids exact.

## Aliases and tags

hedged requests, request hedging, speculative execution, speculative retry,
tied requests, tail latency, Tail at Scale, gRPC hedging, hedgingDelay,
maxAttempts, Cassandra speculative execution, ConstantSpeculativeExecutionPolicy,
hedge budget, cancel losers, p95 hedge, first-wins, cross-cancellation.

## References

Primary mechanisms, ownership tables, and counterexamples:
`references/hedging-tables.md`.
