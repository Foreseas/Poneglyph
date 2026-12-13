# Profile performance bottlenecks: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when something is too slow or too expensive and the cause is not yet
proven: an endpoint with a bad p95/p99, a batch job that takes hours, a page
that janks, a service that falls over under load, memory or CPU cost that
grew. Inputs are the workload that shows the problem, a target (a latency
percentile, a throughput, a duration, a cost) and access to run or observe
the system. Produce the bottleneck, the evidence that it dominates, the fix or
recommendation, and a before/after comparison measured the same way. If no
target exists, agree one first; "faster" is not a stopping condition.

## Knowledge

Performance work fails mostly through the wrong instrument, not through the
wrong fix. A sampling CPU profiler only sees time spent running on a CPU; a
request that is slow because it waits on a lock, a connection pool, disk, the
network, garbage collection or the scheduler shows up as a quiet CPU profile.
When wall-clock time is much larger than CPU time, the time is off-CPU and
needs off-CPU or wall-clock profiling, tracing, or pool and queue metrics.

Brendan Gregg's USE method turns triage into a checklist: for every resource,
check utilization (time busy), saturation (work queued that cannot be served)
and errors. Resources include software ones: thread pools, connection pools,
locks, worker queues, file descriptors, container and cgroup limits.
Saturation predicts latency better than utilization; a five-minute average of
70 percent can hide seconds at 100 percent, and any non-zero queue matters.
Errors such as retries, timeouts, dropped packets or failed allocations
degrade performance silently and are cheap to check first. USE finds
bottlenecks in resources; per-service RED metrics (rate, errors, duration as a
histogram) and latency decomposition along the request path find the rest.
Low utilization, no saturation and no errors on a resource is also a result:
it removes that resource from the search.

Flame graphs show sampled stacks: width is time, the x-axis is sorted
alphabetically and is not a timeline. A wide plateau is hot code; the same
narrow tower under many parents is a shared utility (serialization, logging,
regex, allocation) worth fixing once. Inverting the graph ranks leaf functions
by total cost.

Amdahl's law bounds every optimization: making a fraction p of the time s
times faster gives an overall speedup of 1 / ((1 - p) + p / s). Removing 10
percent of runtime entirely yields at most 1.11x, and a 5 percent serial
section caps parallel speedup at 20x on any number of cores. The profile
supplies p, so work starts at the largest fraction, not the most suspicious
code.

Some pathologies are worth fixing on sight because they grow with production
scale and stay invisible in development: quadratic work over user-controlled
sizes, a query or remote call inside a loop (N+1), unbounded caches or result
sets, blocking calls on an event loop, per-request creation of poolable
resources, sequential waits on independent I/O, and missing timeouts. Anything
else needs a measurement before it justifies extra complexity.

Latency is a distribution. Means describe no real request; report p50, p95,
p99 and max, aggregate histograms rather than averaging percentiles across
hosts, and remember fan-out: a page that calls 50 backends hits a backend's
p99 on about 39 percent of loads (1 - 0.99^50). A p99 more than about ten
times p50 usually points at queueing, pauses, contention or cache misses
rather than uniformly slow code.

Every number needs a comparable twin. A measurement from a cold cache, a
different machine, a backgrounded or deprioritised process, a tiny dataset or
a closed-loop load generator is not comparable to a production observation;
these traps are collected in
[measurement pitfalls](measurement-pitfalls.md).

## Method

1. Pin the symptom and the target: which operation, which percentile or
   duration, under what load and data, and what number counts as done. Record
   a baseline with the same measurement that will judge the fix.
2. Triage the whole system before zooming in. Check errors first, then
   utilization and saturation of CPU, memory, disk, network, and the
   software resources on the request path (pools, queues, locks, limits).
   Compare wall time with CPU time for the slow operation.
3. Pick the instrument from the triage. CPU-bound: sampling CPU profiler and
   flame graph, ideally on production-like data and load (sampling at about
   49 to 99 Hz is usually safe in production). Off-CPU: wall-clock or off-CPU
   profiles, tracing spans across services, lock and pool wait metrics, GC
   logs. Memory growth: heap or allocation profiles compared between two
   points in time. Many small remote calls: count round trips and queries per
   request before timing anything.
4. Attribute the time. Find the frames, spans or resources that hold the
   largest fraction, compute the Amdahl ceiling for fixing each, and state a
   hypothesis that explains the symptom including its shape (why p99 and not
   p50, why only under load, why only for large customers).
5. Confirm the hypothesis cheaply before rewriting: remove or stub the
   suspected cost, shrink the input, or add the missing index in a copy, and
   check that the symptom moves by roughly the predicted amount. If it does
   not move, the attribution was wrong; go back to step 3.
6. Fix the dominant cause with the smallest change that removes it: fewer
   round trips, batching, an index, a better algorithm, bounded concurrency,
   moving work off the hot path, or adding capacity where saturation is
   real. Prefer removing work over making it faster.
7. Re-measure with the identical workload, data, environment and statistics
   as the baseline, and report the distribution, not one run. Re-profile,
   because a removed bottleneck exposes the next one; stop when the target is
   met, not when ideas run out.
8. Protect the result. Prefer deterministic guards in CI (queries per
   request, allocations per operation, bundle bytes, round trips) over raw
   timing thresholds, and keep a benchmark or load test with a noise-aware
   comparison for the hot path.

## Boundaries and failure modes

Common failures are optimising before measuring, profiling CPU when the time
is spent waiting, trusting averages or a single run, benchmarking on toy data
or an empty cache, closed-loop load tests that hide stalls, micro-benchmarks
the compiler optimised away, comparing runs from different machines or
priorities, polishing a function that is a small fraction of the total,
caching a slow result instead of removing the slow work, adding threads to a
saturated lock or pool, and declaring victory without re-profiling.

A faster result is suspicious when the output did not change and nobody can
say which work was removed; it may mean the work is no longer happening.
Optimisations must not weaken correctness or security: caches keyed on
identity, size limits, timeouts and constant-time comparisons are not
overhead to remove. When the bottleneck is a resource that is genuinely
saturated by legitimate load, the answer is capacity, load shedding or
backpressure rather than code tuning. For a slowdown that appeared between two
versions, find the change by bisection first; for retry storms and timeouts
under overload, use the backoff and timeout skill.

Completion means the target and baseline were defined, triage covered errors,
utilization and saturation, the dominant cost was attributed with an
instrument that matches its nature, its share and the expected gain were
stated, the fix was confirmed with a comparable before/after distribution,
and a guard against regression was proposed or added.
