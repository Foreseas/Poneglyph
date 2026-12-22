---
name: profile-and-fix-memory-leaks-in-services
description: "use this when a long-running backend service's RSS or heap climbs steadily until OOMKill: distinguishing genuine retained-object leaks from allocator fragmentation or normal cache warmup, capturing 3-snapshot heap diffs under steady load (Node/V8, Python tracemalloc/memray, Go pprof, JVM), tracing dominator retainer paths and verifying flat memory after the fix. Not for one-off batch script tuning."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "performance, memory-leaks, profiling, debugging, backend, observability"
  example-task: "Diagnose a Node.js API service whose container RSS grows from 250 MB to 2 GB over 12 hours using V8 heap snapshots and fix the leaking cache."
---
# Profile and fix memory leaks in services

## When to use / not
- Use for investigating monotonic memory growth and OOMKills in long-running server processes.
- Not for Python-specific `tracemalloc` debugging (see `debug-memory-leaks-in-python-programs`), database query plans (see `tune-sql-indexes-and-query-plans`) or static bundle size.

## Steps
1. **Confirm it is a real leak, not normal warmup or GC laziness**: plot heap-used (post-GC), RSS, goroutines/threads and open FDs over hours under steady traffic — a real leak shows a sawtooth whose **troughs after full GC** keep climbing monotonically.
2. **Separate managed-heap leaks from native/off-heap leaks**: if RSS grows while language heap stays flat, inspect native buffers, C extensions, database drivers, uncompressed TLS/zlib buffers, jemalloc/glibc arena fragmentation or leaked OS threads/FDs.
3. **Reproduce under controlled synthetic load**: run a staging replica with realistic request mix (including error paths and websocket disconnects!) so the leak accelerates from days to minutes.
4. **Take the 3-snapshot heap diff (and protect heap dumps as sensitive data)**: (1) warm up + GC -> Snapshot 1, (2) N requests + GC -> Snapshot 2, (3) N requests + GC -> Snapshot 3; distinguish **sampled allocation profiles** (e.g. Go `pprof -inuse_space`, V8 sampling profiler—show allocation call sites) from full **object-retention / dominator graphs** (Node heapdump, JVM `jcmd GC.heap_dump` + MAT—show what retains objects); treat all heap dumps as secret/PII-bearing and store/delete them securely.
5. **Follow the retainer / dominator tree to the GC root**: look for classic culprits — unbounded in-memory `Map`/dict caches without LRU/TTL, event listeners never unsubscribed, closures capturing request contexts, global arrays/metrics with unbounded label cardinality, unclosed HTTP response bodies/DB cursors.
6. **Fix with explicit bounds and cleanup**: enforce max-entry LRU caps + TTLs, `try/finally` / `defer` resource cleanup, `WeakMap`/`WeakRef` where appropriate and explicit listener teardown on disconnect.
7. **Verify flat post-GC baseline under soak test**: re-run the same load test for 30–60 minutes and confirm post-GC heap and RSS plateau cleanly before deploying.

## Pitfalls
- Taking a single heap snapshot and chasing the largest normal object (like a static lookup table) instead of diffing what grew between snapshots.
- Blindly raising container memory limits without diagnosing the slope — it only delays the OOMKill by a few hours.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
