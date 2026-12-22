---
name: benchmark-cli-commands-with-hyperfine
description: "use this when you need to compare the runtime of command-line tools, scripts or build steps reliably with hyperfine: warmup, multiple runs, preparation commands, parameter scans, statistics and exported results. Not for profiling inside a program."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "benchmarking, hyperfine, performance, cli, measurement"
  example-task: "Compare two compression settings on a 2 GB log file and report mean, stddev and speedup."
---
# Benchmark CLI commands with hyperfine

## When to use / not
- Use for whole-command timing.
- Not for function-level profiling (see profile-performance-bottlenecks).

## Steps
1. Compare commands with warm caches using disposable output paths so existing files are never overwritten: `hyperfine --warmup 3 'zstd -3 -k f -o /tmp/bench-3.zst -f' 'zstd -10 -k f -o /tmp/bench-10.zst -f'`.
2. Measure cold-cache behaviour with `--prepare` (e.g. dropping Linux page caches ONLY on an isolated benchmark host, never on shared/production machines, as it requires root and evicts system caches).
3. Use enough runs (--runs 20 or more for fast commands) and read mean ± σ plus min/max.
4. Scan parameters: hyperfine -P threads 1 8 'tool --threads {threads}'.
5. Export results: --export-markdown bench.md --export-json bench.json for later comparison.
6. Run on an idle machine, power plugged in, same input files; note CPU and versions.

## Pitfalls
- Single timings with time: noise dominates.
- Benchmarks that write output files and get faster on later runs: add --prepare cleanup.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
