---
name: detect-data-races
description: "Use this when a program has intermittent wrong values, crashes or corrupted maps under concurrency. Covers Go -race, ThreadSanitizer for C/C++/Rust, Java and .NET approaches, making races reproducible in tests, and common racy patterns (lazy init, maps, counters, closures)."
metadata:
  version: "1.0.1"
  tags: "data-race, race-detector, threadsanitizer, go-race, concurrency-bugs, tsan, memory-model"
  example-task: "Our Go service sometimes panics with 'concurrent map writes' and counters are off. Find all races and fix them."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Detect data races

## Decision table

| Situation | Do |
| --- | --- |
| Go | go test -race ./... and run a race-enabled build under realistic load in staging |
| C/C++ | -fsanitize=thread, run tests |
| Rust | safe Rust rejects data races at compile time; audit unsafe blocks |
| Shared counters | atomics |
| Shared maps | mutex-guarded or concurrent map |
| Lazy initialization | sync.Once / Lazy<T> / std::call_once; double-checked locking only with real atomics (Java volatile, C++ std::atomic), never C++ volatile |

## Commands and code

```bash
go test -race -count=20 ./...
go build -race -o app-race . && ./app-race   # ~5-10x CPU, 5-10x memory
clang++ -fsanitize=thread -g -O1 main.cpp && ./a.out
GORACE='halt_on_error=1 history_size=7' go test -race ./pkg/...
```

## Pitfalls

- The race detector only finds races that execute during the run; it has no false positives but many false negatives.
- Benign-looking races on 64-bit words can still tear on some platforms and break compiler assumptions.
- Copying a struct that contains a mutex copies the lock state; go vet copylocks catches it.
- Java HashMap under concurrent writes can loop forever on older JDKs; use ConcurrentHashMap.
