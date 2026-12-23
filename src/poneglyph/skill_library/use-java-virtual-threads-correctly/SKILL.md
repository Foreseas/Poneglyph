---
name: use-java-virtual-threads-correctly
description: "Use this when adopting Java 21+ virtual threads (Project Loom) in servers or batch code. Covers when they help (blocking I/O concurrency), pinning on synchronized and native calls (improved in JDK 24), not pooling virtual threads, limiting concurrency with semaphores, ThreadLocal costs, and framework switches (Spring Boot spring.threads.virtual.enabled)."
metadata:
  version: "1.0.0"
  tags: "virtual-threads, project-loom, java21, pinning, concurrency, spring-boot, java"
  example-task: "We enabled virtual threads in Spring Boot and the database connection pool is now exhausted, and some requests stall. Use virtual threads correctly."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Use java virtual threads correctly

## Decision table

| Situation | Do |
| --- | --- |
| Many concurrent blocking I/O tasks | Executors.newVirtualThreadPerTaskExecutor() |
| Downstream has limited capacity (DB pool, API rate) | Semaphore around the call; virtual threads remove the old thread-pool cap |
| Stalls on JDK 21-23 | find pinning (-Djdk.tracePinnedThreads=full / JFR VirtualThreadPinned); replace synchronized around blocking I/O with ReentrantLock |
| CPU-bound work | platform thread pools; virtual threads give no speedup |

## Commands and code

```java
try (var exec = Executors.newVirtualThreadPerTaskExecutor()) {
    var sem = new Semaphore(20);  // match DB pool size
    for (var id : ids) exec.submit(() -> {
        sem.acquire();
        try { return repo.load(id); } finally { sem.release(); }
    });
}
// Spring Boot 3.2+: spring.threads.virtual.enabled=true
```

## Pitfalls

- Pooling virtual threads defeats their purpose; create one per task.
- Unbounded concurrency moves the bottleneck to databases and APIs.
- JDK 24 (JEP 491) removed most synchronized pinning; on 21 it still pins carrier threads.
- Large ThreadLocal caches multiplied by millions of virtual threads consume lots of memory.
