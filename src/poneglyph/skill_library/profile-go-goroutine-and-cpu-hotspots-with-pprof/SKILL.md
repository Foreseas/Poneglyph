---
name: profile-go-goroutine-and-cpu-hotspots-with-pprof
description: "use this when diagnosing high CPU usage, heap growth, mutex contention, or goroutine leaks in a Go service using `net/http/pprof` and `go tool pprof` flamegraphs safely without exposing debug endpoints publicly. Not for kernel-level C/eBPF profiling."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "programming, golang, pprof, performance, profiling"
  example-task: "Capture a 30-second Go CPU profile and goroutine dump over localhost pprof to isolate a leaky goroutine and hot JSON loop."
---
# Profile Go goroutine and CPU hotspots with pprof

## When to use / not
- A Go service has rising memory/goroutine counts, elevated tail latency, or high CPU utilization under load.
- Profiling non-Go native C libraries or OS kernel drivers (use Linux `perf` or eBPF).

## Steps
1. Bind `net/http/pprof` handlers ONLY to a private loopback or admin port (`127.0.0.1:6060`), NEVER on the public internet-facing HTTP mux (exposing `/debug/pprof` leaks memory/env details and enables DoS).
2. Capture a 30-second CPU profile under representative load, binding the local pprof web UI explicitly to loopback (`127.0.0.1:8081`): `go tool pprof -http=127.0.0.1:8081 http://127.0.0.1:6060/debug/pprof/profile?seconds=30` (or save locally via `curl` for offline analysis).
3. Inspect the Flame Graph and `top -cum` view: distinguish `flat` time (time spent directly in the function) from `cum` time (time spent in the function plus its callees).
4. For memory bloat, inspect live retained memory (`-inuse_space`) and cumulative allocations (`-alloc_space`) separately across two heap profiles taken 10 minutes apart: `go tool pprof -inuse_space -diff_base heap1.pb.gz heap2.pb.gz` and `go tool pprof -alloc_space -diff_base heap1.pb.gz heap2.pb.gz`.
5. For goroutine leaks, fetch `/debug/pprof/goroutine?debug=2` (or `go tool pprof .../goroutine`) and look for thousands of goroutines parked at the same channel send/receive, `http.Response.Body` not closed, or un-canceled `context.Context`.
6. Benchmark before and after any optimization with `go test -bench=. -benchmem -count=6` and `benchstat` to verify real improvement.

## Pitfalls
- Importing `_ "net/http/pprof"` when your public API uses `http.DefaultServeMux`—this silently exposes `/debug/pprof/` to the public internet!
- Looking only at `inuse_space` when the real bottleneck is high `alloc_space` driving constant GC pauses.
- Optimizing a function that accounts for 1% of CPU because you guessed instead of reading the flamegraph.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
