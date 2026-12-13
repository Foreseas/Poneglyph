---
name: profile-performance-bottlenecks
description: "Find where time or resources actually go when a program, endpoint, job or page is slow, and prove a fix: USE and RED triage, on-CPU versus off-CPU profiling, tracing, Amdahl bounds, and a comparable before/after measurement. Use for bad p95/p99 latency, slow batch jobs, low throughput at modest CPU, memory growth, or a claimed optimization. Gives the tool commands and pitfalls models usually miss: off-CPU waits invisible to CPU profilers, coordinated omission in load generators, averaging percentiles, cgroup CPU throttling, JIT warm-up, missing frame pointers, Go block and mutex profiles that are off by default."
metadata:
  version: "1.0.1"
  tags: "performance, profiling, slow, latency, throughput, bottleneck, flame-graph, flamegraph, off-cpu, use-method, red-metrics, saturation, amdahl, p99, percentiles, tail-latency, benchmark, load-test, coordinated-omission, optimization, n+1, event-loop-lag, cpu-bound, io-bound, speed-up, py-spy, async-profiler, pprof, perf, flame-graph, off-cpu, coordinated-omission, cpu-throttling"
  requires: "code-reading, command-execution, test-execution"
  example-task: "The orders endpoint takes 2 seconds at p99 under load although CPU sits at 40 percent; find the real bottleneck and show that the fix helps."
  resources: "references/measurement-pitfalls.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (USE method, RED, Amdahl); tool flags from general knowledge of py-spy, async-profiler, Go pprof, Linux perf and k6 docs, not re-read in this pass"
  not-checked: "flag spellings in the newest releases of each profiler"
---

# Profile performance bottlenecks

Inputs: the workload that shows the problem, a numeric target (percentile,
throughput, duration, cost), and access to run or observe the system.
Output: the bottleneck, evidence that it dominates, the fix, and a
before/after measured the same way. No target: agree one first.

## Decision rules

- High latency at modest CPU means waiting, not computing: locks, pool or queue waits, I/O, GC pauses, throttling. A CPU profiler will show nothing useful; use off-CPU or wall-clock profiles and traces.
- Triage with USE per resource (utilization, saturation, errors), including software resources: thread, connection and worker pools, locks, file descriptors, cgroup limits. Any non-zero queue matters more than average utilization.
- Containers: check CPU throttling (`cpu.stat` `nr_throttled`, `throttled_usec` in cgroup v2); a pod at 40 percent average can be throttled every 100 ms period and add tail latency.
- Load tests must not hide latency: closed-loop tools that wait for each response suffer coordinated omission. Use constant-arrival-rate load (k6 `constant-arrival-rate`, wrk2 `-R`) and record full histograms.
- Never average percentiles across hosts or windows; merge histograms. Report p50, p99 and max with sample counts.
- Bound the payoff with Amdahl before optimizing: speeding up a fraction p by s gives 1 / ((1 - p) + p / s); 10 percent of runtime removed entirely is at most 1.11x.
- Measure optimized builds after warm-up (JIT, caches, connection pools); discard warm-up iterations; same data size and hardware for before and after.

## Tool commands (check versions)

| Runtime | On-CPU | Off-CPU or wall clock |
| --- | --- | --- |
| Python | `py-spy record -o cpu.svg --pid PID` | `py-spy record --idle ...`; `py-spy dump` for stuck threads |
| JVM | async-profiler `-e cpu` | async-profiler `-e wall`, `-e lock`; JFR |
| Go | `/debug/pprof/profile?seconds=30` | block and mutex profiles need `runtime.SetBlockProfileRate` and `SetMutexProfileFraction` first; `/debug/pprof/trace` |
| Node | `node --cpu-prof` | event-loop delay (`perf_hooks.monitorEventLoopDelay`), async traces |
| Native, any | `perf record -F 99 -g` (needs frame pointers or `--call-graph dwarf`) | bpftrace or BCC `offcputime` |

Databases: `EXPLAIN (ANALYZE, BUFFERS)` on the slow query with production-like
data; pool wait time is often larger than query time.

## Method

1. Reproduce at the target load with constant arrival rate; capture histograms.
2. USE and RED triage; decompose latency along the request path with traces.
3. Profile the dominant part with the right profiler (on-CPU or off-CPU).
4. Estimate the payoff with Amdahl; fix the largest share first.
5. Re-run the identical load and compare distributions; keep the raw data.

Pitfalls in detail: [measurement pitfalls](references/measurement-pitfalls.md).
Longer background: [background](references/background.md).

## Boundaries

Query plans and indexes: SQL index tuning skill. Overload and queues:
backpressure skill. Done when the bottleneck is shown to dominate, the fix
moves the target metric under identical load, and the data is kept.
