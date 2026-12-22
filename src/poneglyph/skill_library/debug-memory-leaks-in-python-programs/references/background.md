# Debug memory leaks in Python programs: background

## Notes
`tracemalloc` tracks Python allocations only (not native C `malloc`/`mmap`); divergence between flat `tracemalloc` and rising RSS is a strong clue to investigate native extensions, subprocesses or allocator fragmentation rather than definitive proof on its own.

## Result format
RSS curve before/after, tracemalloc top-10 diff tracebacks, root cause category (Python ref vs C extension), fix and soak-test delta.

## Failure cases
- Cycle involves objects with legacy finalizers or complex refs: inspect gc.garbage / gc.get_referrers() (or objgraph) to draw the shortest reference chain back to a root.
- Leak appears only in production under concurrency: expose a protected on-demand snapshot/RSS endpoint (never public) or trigger tracemalloc on SIGUSR1.

## Sources (checked 2026-12-22)
- Python official tracemalloc and gc documentation (docs.python.org/3/library/tracemalloc.html)
- CPython memory profiling and lru_cache caveat notes (pythonspeed.com)
