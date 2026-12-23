---
name: set-container-resource-limits
description: "Use this when setting Kubernetes CPU and memory requests and limits, or debugging latency spikes at low average CPU, OOMKilled pods (exit code 137) or runtimes that size themselves wrong inside containers: JVM heap and threads, Go GOMAXPROCS and GOMEMLIMIT, Node heap, Python worker counts. Covers CFS throttling, QoS classes and eviction, memory request equal to limit, non-heap memory, throttling metrics, LimitRange defaults and autoscaling on requests."
metadata:
  version: "0.1.0"
  tags: "kubernetes, resources, requests, limits, cpu-limit, cfs-throttling, memory-limit, oomkilled, exit-137, qos-class, guaranteed, burstable, jvm-container, maxrampercentage, gomaxprocs, gomemlimit, node-heap, hpa, limitrange"
  requires: "code-reading"
  example-task: "A Java service with cpu limit 1 and memory limit 1Gi shows p99 spikes at 30 percent average CPU and restarts with exit 137 although heap is 400 MB; a Go sidecar runs in the same pod."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  sources: "Kubernetes docs (resource management, QoS classes, node-pressure eviction, LimitRange), Linux CFS bandwidth docs, OpenJDK container support flags, Go 1.25 release notes (container-aware GOMAXPROCS), Go runtime docs (GOMEMLIMIT)"
  not-checked: "in-place pod resize status per Kubernetes version; cgroup v1-only clusters"
---

# Set container resource limits

Inputs: measured CPU and memory per pod at p50 and peak (from metrics, not
guesses), runtime and version, latency targets, and the autoscaler config.
Output: requests, limits and runtime flags per container, with the metrics
that prove them.

## Decision table

| Resource | Setting | Why |
| --- | --- | --- |
| CPU request | p90-ish real usage | scheduling and fair share under contention; HPA percent is relative to it |
| CPU limit, latency-sensitive service | none, or well above peak | a limit throttles bursts per 100 ms period even when average use is low |
| CPU limit, batch or noisy tenant | set, and accept throttling | protects neighbours |
| Memory request and limit | equal, above measured peak plus headroom | exceeding the limit can end in an OOM kill; enforcement is reactive (reclaim pressure may slow the container first) |
| Guaranteed QoS needed (critical pods) | request = limit for CPU and memory in every container | last candidate under node pressure only while usage stays within requests (eviction ranks usage over requests and priority, not QoS class) |

## Rules

- CFS throttling: with `limits.cpu: 1` a pod may use 100 ms of CPU per 100 ms period; ten threads busy for 10 ms each exhaust it and the pod stalls for the rest of the period. Average CPU of 30 percent says nothing. Compare `rate(container_cpu_cfs_throttled_periods_total[5m]) / rate(container_cpu_cfs_periods_total[5m])` (a share of affected periods, not of lost CPU time; raw counters hide recent throttling).
- Exit code 137 plus reason `OOMKilled` means the container exceeded its memory limit (or the node OOM killer hit it). Heap graphs do not show it: count heap + metaspace + thread stacks + direct buffers + code cache + native libraries + page cache that counts against the cgroup.
- JVM (container-aware since JDK 10 and 8u191): default `MaxRAMPercentage` is 25 percent (small heaps of about 125 MB use `MinRAMPercentage`, default 50). Set `-XX:MaxRAMPercentage` (often 60-75) and leave the rest for non-heap; use `-XX:NativeMemoryTracking=summary` to see it. Since JDK 19 CPU shares (requests) are ignored when computing available processors, so thread pools follow the CPU limit only: print `Runtime.availableProcessors()` inside the container.
- Go: since Go 1.25 the default GOMAXPROCS respects the cgroup CPU limit (rounded up) when the module's `go.mod` says go 1.25 or higher; otherwise it uses host cores (use automaxprocs). Set `GOMEMLIMIT` to about 90 percent of the memory limit so the GC works before the kill; it is a soft limit that excludes cgo and other native memory and memory-backed `emptyDir` volumes, so budget those separately.
- Node: set `--max-old-space-size` below the limit, leaving room for buffers and native memory.
- Python and others: `os.cpu_count()` returns host CPUs; size worker counts from the container's CPU, not the node.
- A namespace `LimitRange` can inject default limits into pods that set none; read the live pod spec.
- Requests too low cause noisy-neighbour slowdowns and wrong HPA decisions; too high wastes nodes. Re-measure after each runtime upgrade.

## Verify

- `kubectl describe pod`: last state reason (`OOMKilled`) and QoS class.
- Throttling ratio under load below a few percent for latency-critical pods.
- Load test at peak with the final flags: no OOM kills, GC pauses and p99 within target.

## Pitfalls

- Copying requests = limits for CPU everywhere and then fighting throttling.
- Setting heap equal to the memory limit.
- Sidecars with no requests, so the pod's real need is under-scheduled and CPU-utilization autoscaling is undefined for the pod (set requests on every container or use a `ContainerResource` metric).
