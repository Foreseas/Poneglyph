---
name: prevent-application-deadlocks
description: "Use this when threads or tasks in application code hang because of mutexes, nested locks, thread pools waiting on themselves, or channels. Covers global lock ordering, never holding locks across callbacks or I/O, pool starvation deadlocks, try-lock with timeout for detection, and capturing thread dumps."
metadata:
  version: "1.0.1"
  tags: "deadlock, lock-ordering, mutex, thread-dump, pool-starvation, concurrency, threads"
  example-task: "Our Java service freezes every few days; restarts fix it. Find whether it is a deadlock and prevent it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Prevent application deadlocks

## Decision table

| Situation | Do |
| --- | --- |
| Two or more locks needed together | define one global order (e.g. by account id) and always acquire in it |
| Calling unknown code (callbacks, listeners, logging sinks) | release locks before calling out |
| Tasks submit subtasks to the same bounded pool and wait | separate pools or non-blocking composition |
| Freeze in production | take thread dumps (jstack, dotnet-stack, py-spy dump, SIGQUIT for Go) |

## Commands and code

```bash
jstack -l <pid> | grep -A20 'Found one Java-level deadlock'
dotnet-stack report -p <pid>
py-spy dump --pid <pid>
kill -QUIT <pid>   # Go: prints all goroutine stacks, then exits; use the pprof goroutine endpoint for repeated dumps
# lock order: lock(min(a.id,b.id)) then lock(max(a.id,b.id))
```

## Pitfalls

- Recursive acquisition of a non-reentrant lock (Go sync.Mutex, Python Lock) deadlocks a single thread.
- Holding a lock while awaiting (async) blocks other tasks and can deadlock the event loop; use async locks and short sections.
- Thread dumps taken once can mislead; take 3 dumps a few seconds apart.
- Timeouts on lock acquisition turn hangs into errors you can see; log the holder.
