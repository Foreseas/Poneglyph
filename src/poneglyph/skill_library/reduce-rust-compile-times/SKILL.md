---
name: reduce-rust-compile-times
description: "Use this when Rust builds are slow in development or CI. Covers measuring with cargo build --timings, incremental and profile settings, faster linkers (mold, lld), sccache, splitting crates in a workspace, reducing generic monomorphization and proc-macro cost, cargo check in the loop, and CI caching."
metadata:
  version: "1.0.1"
  tags: "rust-compile-times, cargo, build-performance, sccache, mold, workspace, ci"
  example-task: "Our Rust workspace takes 9 minutes to build in CI and 40 seconds for incremental builds locally. Speed it up."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Reduce rust compile times

## Decision table

| Situation | Do |
| --- | --- |
| Find hot crates | cargo build --timings (HTML report) |
| Link time dominates incremental builds | mold or lld linker (lld default on x86_64 Linux since Rust 1.90) |
| CI | cache target and registry (Swatinem/rust-cache), or sccache |
| Dev profile | debug = "line-tables-only", opt-level 1 for heavy dependencies via profile overrides |

## Commands and code

```toml
# .cargo/config.toml
[target.x86_64-unknown-linux-gnu]
rustflags = ["-C", "link-arg=-fuse-ld=mold"]
# Cargo.toml
[profile.dev]
debug = "line-tables-only"
[profile.dev.package."*"]
opt-level = 1
# cargo build --timings && open target/cargo-timings/cargo-timing.html
```

## Pitfalls

- A single crate parallelizes only code generation (codegen-units); splitting into workspace crates along dependency lines adds parallel and incremental reuse.
- Heavy generic functions instantiate per type; use dyn or non-generic inner functions.
- Duplicate dependency versions compile twice; cargo tree -d finds them.
- Feature unification can enable expensive features; check with cargo tree -e features.
