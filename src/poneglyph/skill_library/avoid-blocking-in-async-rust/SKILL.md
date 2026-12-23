---
name: avoid-blocking-in-async-rust
description: "Use this when Tokio or async-std applications stall, deadlock, or have high latency. Covers blocking calls inside async tasks, spawn_blocking and block_in_place, holding std::sync::Mutex guards across .await, tokio::sync::Mutex trade-offs, CPU-heavy work, and detecting it with tokio-console."
metadata:
  version: "1.0.1"
  tags: "async-rust, tokio, spawn-blocking, mutex-across-await, blocking, rust, latency"
  example-task: "Our Axum service's latency spikes when one endpoint reads large files with std::fs and computes checksums; another handler deadlocks holding a mutex across await. Fix both."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Avoid blocking in async rust

## Decision table

| Situation | Do |
| --- | --- |
| Blocking I/O or sync libraries | tokio::task::spawn_blocking or tokio::fs |
| CPU-heavy computation | spawn_blocking or a rayon pool, return result via oneshot |
| Short critical sections without .await | std::sync::Mutex is fine; drop guard before awaiting |
| Need to hold a lock across .await | tokio::sync::Mutex (slower), or restructure to message passing |

## Commands and code

```rust
let digest = tokio::task::spawn_blocking(move || sha256_file(&path)).await??; // cannot be aborted: bound concurrency (Semaphore)
{
    let mut g = state.lock().unwrap();   // std mutex
    g.counter += 1;
}                                          // guard dropped before await
client.send(req).await?;
// diagnose: tokio-console with console-subscriber, RUSTFLAGS="--cfg tokio_unstable"
```

## Pitfalls

- A std MutexGuard held across .await makes the future !Send and can deadlock the runtime's worker.
- block_in_place panics on the current-thread runtime.
- spawn_blocking pool is large (512 default) but not infinite; long-running loops belong on dedicated threads.
- Calling block_on inside an async context panics ('Cannot start a runtime from within a runtime').
