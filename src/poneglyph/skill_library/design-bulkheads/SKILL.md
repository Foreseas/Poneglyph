---
name: design-bulkheads
description: "Isolate capacity so one slow or failing dependency, tenant or request type cannot exhaust threads, connections or memory needed by the rest: per-dependency semaphores or pools, bounded queues, fast rejection, sizing from Little's law, and separate client connection pools. Use when one latent downstream took unrelated endpoints down, when sizing Resilience4j, Polly or p-limit compartments, or reviewing shared executors and connection pools. Gives the traps models usually miss: a shared HTTP or database connection pool under separate semaphores, unbounded wait queues, thread-pool bulkheads with virtual threads or async code, per-route connection defaults, Polly v8 replacing the bulkhead policy, and Hystrix being in maintenance."
metadata:
  version: "1.0.2"
  tags: "bulkhead, bulkheads, bulkhead-isolation, dependency-isolation, thread-pool-isolation, semaphore-isolation, SemaphoreBulkhead, ThreadPoolBulkhead, hystrix-isolation, resilience4j-bulkhead, maxConcurrentCalls, maxWaitDuration, queueCapacity, cascading-failure, concurrency-overload, littles-law, connection-pool-isolation, cell-based, release-it, nygard, azure-bulkhead, aws-dependency-isolation, reserved-concurrency, load-shedding-adjacent, circuit-breaker-adjacent, resilience4j, polly, p-limit, littles-law, connection-pool, virtual-threads"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Payments went latent and filled our shared executor; catalog and cart APIs died too. Add per-dependency semaphore or thread-pool bulkheads so payments saturates only its compartment, reject when full, keep catalog healthy, and do not enlarge pools during the incident."
  resources: "references/bulkhead-tables.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (Nygard bulkheads, Azure bulkhead pattern); Resilience4j, Polly v8 and HTTP client pool behaviour from general knowledge, not re-read in this pass"
  not-checked: "current default values of Resilience4j and Apache HttpClient pools"
---

# Design bulkheads

Inputs: dependencies and request types with rate and latency (p50, p99),
shared resources (executors, connection pools, event loop, memory), the
runtime model (threads, virtual threads, async), and which work is critical.
Output: compartments with sizes and reasons, rejection behaviour, pool
layout, metrics, failure tests.

## Decision rules

- Size each compartment with Little's law: in-flight = arrival rate x latency. Use the latency you are willing to tolerate (for example p99), add modest headroom, and cap there; a bigger compartment just holds more stuck work.
- Bound the wait: zero or a short max wait, then reject with a distinct "compartment full" error the caller can map to fallback or 503. Unbounded queues move the outage into memory and latency.
- Semaphores isolate concurrency but not the resources beneath: if every compartment shares one HTTP connection pool or one database pool, the slow dependency still takes all connections. Give each critical dependency its own client pool (or per-route limits) sized at or below its semaphore.
- Check per-route connection defaults; many HTTP clients allow only a handful of connections per host by default, which becomes an accidental, shared bulkhead.
- Async code and virtual threads: thread-pool bulkheads do nothing useful; use semaphores or concurrency limiters around the awaited call (Resilience4j `SemaphoreBulkhead`, Polly v8 `AddConcurrencyLimiter` which replaces the v7 bulkhead policy, Node `p-limit` per dependency).
- Netflix Hystrix is in maintenance mode; do not start new work on it.
- Combine with timeouts (so slots free up) and a circuit breaker (so a dead dependency stops consuming slots); do not merge their settings.
- Critical paths get reserved capacity (separate compartment or priority) that batch and background work cannot borrow.
- Tenants and request types can be compartments too; cross-host isolation of tenants belongs to cells and shuffle sharding.

## Method

1. Map dependencies, shared resources, rates and latencies; mark critical paths.
2. Compute sizes with Little's law; tables in [bulkhead tables](references/bulkhead-tables.md).
3. Split connection pools per critical dependency; set max waits and rejection errors.
4. Emit per-compartment metrics: in-flight, rejected, wait time, pool exhaustion.
5. Test: make one dependency hang; other endpoints keep their latency, the hung compartment rejects quickly, and recovery is automatic.

Background: [background](references/background.md).

## Boundaries

Timeouts and retries: backoff and timeouts skill. Health-based fail-fast:
circuit breakers skill. Per-client quotas: rate limits skill. Tenant
isolation across hosts: shuffle sharding and cells skill. Done when a hung
dependency is contained to its compartment in a test.
