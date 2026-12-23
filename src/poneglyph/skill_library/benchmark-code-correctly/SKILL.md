---
name: benchmark-code-correctly
description: "Use this when comparing performance of two implementations or checking for regressions with microbenchmarks. Covers JMH, BenchmarkDotNet, Go testing.B, criterion, pytest-benchmark, warmup and JIT effects, dead-code elimination, noise control, statistics, and CI benchmark comparison."
metadata:
  version: "1.0.1"
  tags: "benchmarking, microbenchmark, jmh, benchmarkdotnet, go-benchmark, criterion, performance"
  example-task: "A colleague claims the new JSON parser is 3x faster based on a loop with System.currentTimeMillis. Measure it properly."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Benchmark code correctly

## Decision table

| Situation | Do |
| --- | --- |
| JVM | JMH with Blackhole |
| .NET | BenchmarkDotNet |
| Rust | criterion |
| Python | pyperf |
| Comparing versions | run both in the same session, multiple iterations, compare distributions (benchstat, criterion reports) |
| CI regression gates | dedicated runner or relative comparison; shared runners are noisy |

## Commands and code

```bash
go test -bench=Parse -benchmem -count=10 ./... > new.txt
benchstat old.txt new.txt
dotnet run -c Release --project Bench -- --filter '*Parse*'
python -m pyperf system tune   # reduce noise on Linux
```

## Pitfalls

- Results unused by the program get eliminated by the compiler; consume them (Blackhole, black_box, sink variable).
- Debug builds and attached debuggers distort results; always Release/optimized.
- Single runs mean nothing; look at variance and confidence intervals.
- Microbenchmarks with tiny inputs fit in cache; also test realistic sizes.
