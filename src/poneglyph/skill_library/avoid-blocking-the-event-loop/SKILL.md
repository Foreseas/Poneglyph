---
name: avoid-blocking-the-event-loop
description: "Use this when Node.js or Python asyncio services have latency spikes, timeouts or health check failures caused by CPU-heavy or blocking calls on the event loop. Covers detecting loop lag, offloading to worker threads or executors, sync APIs to avoid, JSON and regex hot spots, and chunking work."
metadata:
  version: "1.0.1"
  tags: "event-loop, blocking-io, asyncio, nodejs, worker-threads, run-in-executor, latency"
  example-task: "Our FastAPI service times out health checks when one endpoint resizes images and another uses requests.get inside async def. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Avoid blocking the event loop

## Decision table

| Situation | Do |
| --- | --- |
| Blocking library inside async code (requests, psycopg2, time.sleep) | async client or asyncio.to_thread / run_in_executor |
| CPU-heavy work (image, crypto, big JSON) | process pool or worker_threads; Python threads help only while native code releases the GIL, or on free-threaded builds |
| Node sync APIs (fs.readFileSync, crypto.pbkdf2Sync, zlib sync) in handlers | async versions |
| Need to see stalls | asyncio debug mode slow_callback_duration; Node monitorEventLoopDelay |

## Commands and code

```python
import asyncio
data = await asyncio.to_thread(blocking_call, arg)   # I/O-bound blocking libs
loop = asyncio.get_running_loop()
img = await loop.run_in_executor(process_pool, resize, raw)  # CPU-bound
# detect: PYTHONASYNCIODEBUG=1, loop.slow_callback_duration = 0.05
// Node: const h = perf_hooks.monitorEventLoopDelay(); h.enable(); h.percentile(99)
```

## Pitfalls

- In FastAPI, plain def endpoints run in a thread pool, but async def endpoints run on the loop; blocking calls in async def stall everything.
- Default thread pool sizes are small (Node libuv 4, asyncio default executor min(32, cpu+4)); heavy offloading needs a sized pool.
- JSON.parse/stringify of multi-MB payloads blocks Node for tens of ms.
- Catastrophic regex backtracking blocks the loop entirely (see ReDoS skill).
