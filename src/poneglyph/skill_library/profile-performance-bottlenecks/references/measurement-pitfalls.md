# Measurement pitfalls

Use this when a number is about to justify a decision: a claimed speedup, a
reported regression, a load-test result, or a benchmark comparison. Each item
names the trap, how it distorts the result, and the check that exposes it.

## Choosing the instrument

| Question | Instrument | Blind spot |
|---|---|---|
| Where does CPU time go? | Sampling CPU profiler, flame graph | Time spent waiting |
| Why is wall time much larger than CPU time? | Off-CPU or wall-clock profiler, async-aware tracing | Needs stack context to be useful |
| Where does latency go across services? | Distributed tracing spans | Unsampled or uninstrumented hops |
| Is the kernel or a syscall involved? | Syscall counters, eBPF or perf tracing | Application meaning of the call |
| Why does memory grow? | Two heap or allocation snapshots, diffed | Single snapshot shows size, not growth |
| Is this function faster now? | Benchmark harness with warmup and statistics | Production data shapes |
| Is the system faster under load? | Open-loop load test, latency histogram | Real traffic mix |

Deterministic (tracing) profilers add overhead per call and inflate small,
frequently called functions; sampling profilers have low overhead but miss
short, rare events. Instrumentation that runs only in development sees empty
caches, tiny datasets, no contention and different hardware.

## Benchmarks

- Warm up until just-in-time compilation, caches and branch predictors
  settle; harnesses such as JMH, criterion, go test -bench with benchstat,
  pytest-benchmark or tinybench do this and report spread.
- Take many samples and report median with spread or a confidence interval.
  Two results differ only when the intervals do not overlap or a statistical
  comparison says so.
- Consume results so the compiler cannot delete the measured work.
- Use production-shaped sizes and distributions; sorting sorted arrays or
  hashing tiny strings measures nothing useful.
- Keep the environment fixed: same machine, power and frequency settings, no
  noisy neighbours. On shared CI runners compare ratios against the base
  commit inside the same job, never absolute times across runner types.

## Comparability of runs

A slowdown is a claim about the subject only after the runs are shown to be
comparable. Check machine load, process priority (a job started in the
background by a tool may run niced, which a normal user cannot undo), data
size, cache state, configuration and build mode. A progress percentage is not
a clock: early progress of a test suite or job is rarely linear, so
extrapolating total duration from the first few percent can be wrong by
several times. Wait for the run to finish or measure a fixed slice.

A run that became dramatically faster while producing the same output is a
correctness question before it is a win: confirm the work still happens (for
example, input size reaches the work, the scan still reads every file).

## Latency under load: coordinated omission

A load generator that waits for each response before sending the next request
slows down exactly when the system stalls, so it records one long sample
instead of the many requests that would have arrived during the stall. Gil
Tene's example: a system that answers in 1 ms at 100 requests per second and
then freezes for 100 seconds should show a median near 1 ms but a p75 near 50
seconds; the closed-loop tester instead reports a p99.99 of 1 ms and one
100-second outlier. This measures service time, not response time.

Checks and remedies:

- Compare achieved throughput with the target rate; when achieved is lower,
  latency figures are optimistic by roughly the ratio and requests were
  silently skipped.
- Use open-loop, constant-arrival-rate load (for example wrk2, vegeta, or k6
  with a constant-arrival-rate executor) and measure latency from the intended
  send time, not the actual send time.
- Record histograms with enough resolution (HdrHistogram or similar) and
  always look at the maximum.
- Test the measurement itself: inject an artificial pause into a test system
  and check that the reported percentiles describe it correctly.

## Percentiles and aggregation

- Never average percentiles across hosts or time windows; merge histograms
  and compute percentiles from the merged data.
- Short averaging windows hide bursts: a CPU that is 100 percent busy for a
  few seconds can read 70 percent over five minutes while requests queue.
- Standard deviation does not describe long-tailed latency; percentiles and
  max do.
- With fan-out, the user-facing median can be set by backend tails:
  1 - 0.99^N of requests touch at least one backend p99 when N backends are
  called.

## Live production series

A production metric cannot be re-run thirty times. Compare many offsets or a
long window rather than one now-versus-yesterday pair, and account for daily
and weekly cycles, deploys and traffic mix before attributing a change.
