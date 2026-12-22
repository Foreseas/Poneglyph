# Profile and fix memory leaks in services: background

## Notes
The 3-snapshot technique (warm -> load -> load) eliminates startup noise and pinpoints leaking retainers far faster than guessing from code review.

## Result format
Memory investigation report: metric slope evidence (heap vs RSS), profiler commands, top growing retainer paths, concrete fix and post-fix soak-test verification.

## Failure cases
- Heap snapshot crashes a tight-memory production pod: replicate traffic on a staging instance with 2× memory headroom, or use low-overhead sampling profilers (`pprof` allocs, V8 sampling heap profiler, `memray --live`) instead of stop-the-world full dumps.
- Python/C++ RSS stays high even after objects are freed: check allocator retention (`MALLOC_ARENA_MAX=2` or jemalloc) and confirm whether RSS plateaus under repeated cycles rather than growing unboundedly.

## Sources (checked 2026-12-20)
- Go Diagnostics & pprof Memory Profiling (go.dev/doc/diagnostics)
- Node.js Memory Diagnostics & V8 Heap Snapshots (nodejs.org/en/learn/diagnostics/memory)
- Python tracemalloc & Bloomberg Memray Documentation (docs.python.org/3/library/tracemalloc.html)
