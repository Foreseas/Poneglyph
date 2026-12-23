---
name: profile-rust-binaries-with-cargo-flamegraph-and-dhat
description: "use this when diagnosing CPU hotspots and excessive heap allocations in Rust programs using release-with-debuginfo builds, `cargo-flamegraph`, and `dhat-rs`. Not for profiling unoptimized `cargo run` debug builds."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "performance, rust, profiling, memory, cargo"
  example-task: "Profile a slow Rust JSON parser in release+debug mode to eliminate 4 million redundant `String` heap allocations."
---
# Profile Rust binaries with cargo-flamegraph and dhat

## When to use / not
- A Rust CLI or service runs slower or uses more RAM than expected and you need exact function-level CPU and heap allocation counts.
- You haven't switched from debug mode to `--release` yet (debug Rust runs 10–50x slower).

## Steps
1. Add a dedicated `[profile.profiling]` section in `Cargo.toml` (`inherits = "release"`, `debug = true`) and pass `RUSTFLAGS="-C force-frame-pointers=yes"` when building so you profile optimized code with full symbols and unwindable stacks.
2. Capture a CPU flame graph with `cargo flamegraph --profile profiling -- <args>` (uses `perf` on Linux or `dtrace`/`samply` on macOS) and inspect the widest plateaus to find hot loops, hashing, or serialization overhead.
3. To measure heap allocation churn (total bytes, allocation count, peak live bytes, and call sites), feature-gate `dhat-rs` with BOTH the global allocator (`#[global_allocator] static ALLOC: dhat::Alloc = dhat::Alloc;`) AND a `let _profiler = dhat::Profiler::new_heap();` guard held alive in `main()` until normal exit so `dhat-heap.json` is written on drop.
4. Open `dhat-heap.json` in the official DHAT viewer (`dh_view.html`) and sort by 'Total (bytes)' and 'Total (blocks)' to spot tiny short-lived allocations inside tight loops (`format!`, `to_string()`, un-preallocated `Vec::new()`).
5. Apply targeted fixes (`Vec::with_capacity`, borrowing `&str`/`Cow<'_, str>`, reusing buffers across iterations) and re-measure with `criterion` or `hyperfine` to prove the speedup.

## Pitfalls
- Profiling a debug build (`cargo run`) and optimizing things the LLVM release optimizer completely eliminates.
- Leaving `dhat::Alloc` enabled in production builds—DHAT adds significant runtime overhead and should live strictly behind an opt-in Cargo feature (e.g., `--features dhat-heap`).
- Forgetting `strip = false` or `debug = true` in release profile, leaving only mangled or unreadable symbols in the flame graph.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
