---
name: handle-errors-in-rust
description: "Use this when designing error handling in Rust libraries and applications. Covers thiserror for library error enums, anyhow/eyre for applications, the ? operator with From conversions, adding context, not using unwrap in production paths, error source chains, and panics vs Results across FFI and threads."
metadata:
  version: "1.0.1"
  tags: "rust-errors, thiserror, anyhow, result, error-handling, rust, error-context"
  example-task: "Our Rust CLI uses unwrap() everywhere and a library crate returns Box<dyn Error> strings. Restructure error handling."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle errors in rust

## Decision table

| Situation | Do |
| --- | --- |
| Library crate | enum error type with thiserror, #[from] for wrapped sources, non_exhaustive |
| Application/binary | anyhow::Result with .context() / .with_context() |
| Expected absence | Option, not an error |
| Invariant violations (bugs) | panic/expect with a message explaining the invariant |

## Commands and code

```rust
#[derive(Debug, thiserror::Error)]
#[non_exhaustive]
pub enum ConfigError {
    #[error("cannot read config {path}")]
    Io { path: PathBuf, #[source] source: std::io::Error },
    #[error("invalid config")]
    Parse(#[from] toml::de::Error),
}
// app: let cfg = load(&p).with_context(|| format!("loading {}", p.display()))?;
```

## Pitfalls

- Exposing anyhow::Error from a library prevents callers from matching on error kinds.
- Display of an error should not include its source's message too; error reporters print the chain.
- Panics in spawned threads or tokio tasks surface only on join; check JoinHandle results.
- Do not let a panic unwind through a plain extern "C" boundary: catch_unwind there, or use extern "C-unwind" where both sides support unwinding.
