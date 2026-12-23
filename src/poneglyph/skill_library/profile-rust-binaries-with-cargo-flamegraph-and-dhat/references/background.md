# Profile Rust binaries with cargo-flamegraph and dhat: background

## Notes
In Rust, cutting heap allocation COUNT (allocator lock/bookkeeping churn) often yields bigger wall-clock speedups than micro-optimizing arithmetic.

## Result format
Release-with-debuginfo `flamegraph.svg`, `dhat-heap.json` top-3 allocation hotspots (total blocks/bytes & peak live), and before/after wall-clock benchmark delta.

## Failure cases
- Inlined functions disappear into their caller in the flame graph—interpret the caller line or temporarily add `#[inline(never)]` on suspected helper functions during investigation.
- `dhat` never writes `dhat-heap.json`—ensure the `dhat::Profiler` guard drops cleanly on normal exit (handle `SIGINT` or run a bounded workload rather than `kill -9`).
- High time spent in `alloc` / `jemalloc`—confirm via `dhat` which loop allocates millions of tiny `Vec`/`String` objects and hoist buffer reuse outside the loop.

## Sources (checked 2026-12-23)
- The Rust Performance Book — Profiling (flamegraph, samply, DHAT): https://nnethercote.github.io/perf-book/profiling.html
- cargo-flamegraph Official Repository and Cargo Profile Setup: https://github.com/flamegraph-rs/flamegraph
- dhat-rs Heap Profiling Crate Documentation: https://docs.rs/dhat/latest/dhat/
