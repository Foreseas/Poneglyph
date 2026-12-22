---
name: benchmark-http-services-with-load-tests
description: "use this when load-testing or benchmarking an HTTP API or web service (k6, wrk2, Vegeta, Locust) to measure true throughput, tail latency (p95/p99) and breaking points: designing realistic open-model traffic profiles to avoid coordinated omission, warming caches/JIT, preventing load-generator bottlenecks, correlating latency with CPU/DB/GC metrics and verifying SLO thresholds. Not for single-function microbenchmarks."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "performance, load-testing, benchmarking, http, k6, sre"
  example-task: "Write a k6 constant-arrival-rate load test verifying an orders API holds p99 < 250 ms and error rate < 0.1 % at 300 RPS."
---
# Benchmark HTTP services with load tests

## When to use / not
- Use for measuring realistic HTTP service capacity, tail latency and bottleneck limits under repeatable load.
- Not for debugging memory leaks via heap snapshots (see profile-and-fix-memory-leaks-in-services) or tuning individual SQL queries (see tune-sql-indexes-and-query-plans).

## Steps
1. **Authorize targets, safety ceilings and SLOs first**: confirm explicit authorization on the target environment, use synthetic test data, set hard load ceilings and automatic abort thresholds (error rate / latency / host saturation) before stress testing, and pick smoke, load, stress or soak mode with pass/fail SLOs (e.g. `p99 < 250 ms`, `5xx < 0.1 %`).
2. **Use open-model (constant arrival rate) generators to avoid Coordinated Omission**: closed-loop virtual users slow down when the server stalls, hiding huge queuing delays — prefer `constant-arrival-rate` in k6, `wrk2 -R`, or `vegeta attack -rate`.
3. **Model realistic traffic, not one cached GET endpoint**: mirror production endpoint mix, realistic payload sizes, parameterized distinct IDs (avoid 100 % cache hits on `/items/1`), auth headers and realistic DB row counts.
4. **Warm up the target before recording metrics**: run a 1–3 minute warm-up phase to fill connection pools, JIT-compile hot paths and stabilize autoscalers, discarding warm-up stats from the final summary.
5. **Verify the load generator is NOT the bottleneck**: run the generator on a separate machine/network with adequate CPU, ephemeral ports and `ulimit -n` file descriptors; monitor generator CPU (<70 %) and dropped iterations.
6. **Correlate client latency with server telemetry**: capture p50/p95/p99/p99.9 latency and error codes alongside server CPU, memory/GC pauses, DB active connections/slow queries, thread-pool queues and network saturation so you identify the exact first bottleneck.
7. **Change one variable per run and archive results**: commit the load script, environment specs, git SHA and summary metrics so future releases compare apples-to-apples.

## Pitfalls
- Reporting only mean/average latency while p99 is 4 seconds due to GC pauses or connection-pool queuing.
- Benchmarking against an empty 100-row staging database that hides full table scans and lock contention present at 10 million rows.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
