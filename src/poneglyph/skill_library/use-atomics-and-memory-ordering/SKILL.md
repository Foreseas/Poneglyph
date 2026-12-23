---
name: use-atomics-and-memory-ordering
description: "Use this when writing lock-free flags, counters, or publication of data between threads in C++, Rust, Java, C# or Go. Covers acquire/release vs relaxed vs seq_cst, publishing initialized objects, why volatile is not atomic in C/C++, compare-and-swap loops, and the ABA problem."
metadata:
  version: "1.0.0"
  tags: "atomics, memory-ordering, acquire-release, compare-and-swap, lock-free, volatile, concurrency"
  example-task: "A worker thread sets ready = true after filling a buffer; another thread sometimes reads stale buffer data on ARM. Fix the synchronization."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use atomics and memory ordering

## Decision table

| Situation | Do |
| --- | --- |
| Simple counter, no ordering needed | relaxed atomic increment |
| Publish data then flag | store flag with release, load with acquire |
| Unsure | seq_cst (default) or a mutex; optimize only with tests on weak-memory hardware |
| Update based on old value | CAS loop (compare_exchange_weak in a loop) |

## Commands and code

```rust
static READY: AtomicBool = AtomicBool::new(false);
// writer
unsafe { BUF = data; }
READY.store(true, Ordering::Release);
// reader
if READY.load(Ordering::Acquire) { /* BUF visible */ }
// Java: volatile boolean ready; C#: Volatile.Write / Volatile.Read; Go: atomic.Bool
```

## Pitfalls

- C/C++ volatile gives no atomicity or ordering between threads; use std::atomic.
- Code that works on x86 (strong ordering) can fail on ARM; test there or use loom/relacy.
- ABA: a CAS succeeds after a value changed and changed back; use tagged pointers or epoch reclamation.
- Atomic operations on separate fields do not make a multi-field invariant atomic; use a lock.
