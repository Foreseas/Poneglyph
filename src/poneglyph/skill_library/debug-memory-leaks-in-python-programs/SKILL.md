---
name: debug-memory-leaks-in-python-programs
description: "use this when a long-running Python worker, API or batch script grows steadily in RAM over hours/requests and you need to pinpoint retained objects, cycles or C-extension growth. Not for micro-optimizing peak CPU speed."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, python, debugging, memory-leak, performance"
  example-task: "Use tracemalloc snapshots across two loops of a leaking Python service to identify the exact file and line retaining dict objects."
---
# Debug memory leaks in Python programs

## When to use / not
- Use for CPython workers, FastAPI/Django servers, async jobs or ETL scripts with rising RSS memory.
- Not for pure garbage-collector pause tuning when steady memory stays flat.

## Steps
1. Confirm whether memory truly grows without bound (steady monotonic RSS climb across warm iterations) rather than normal allocator high-water marks after one large request.
2. Enable tracemalloc (tracemalloc.start(25) for frame depth) and take baseline snapshot1 AFTER warmup, run N identical workload iterations, call gc.collect(), then take snapshot2.
3. Diff `snapshot2.compare_to(snapshot1, 'lineno')` (or `'traceback'`) to list top growing **allocation sites** (remember `tracemalloc` shows where objects were allocated, not what holds them alive); confirm retaining references separately (`gc.get_referrers()` / `objgraph`) and check caches, closures, tasks and logging handlers.
4. If tracemalloc stays flat while OS RSS climbs, suspect C extensions (numpy, pandas, PyTorch, Pillow, OpenSSL), subprocess buffers or arena fragmentation—isolate by inspecting RSS per request batch and checking native allocators/versions or recycling workers cleanly.
5. Fix the retention source (bounded cache with maxsize/TTL, WeakKeyDictionary, closing resources/contexts, dropping large refs before awaiting), add a small regression test running repeated iterations with a growth bound, and verify flat RSS under soak load.

## Pitfalls
- Comparing snapshot0 before warmup against post-warmup: flags normal one-time module imports as "leaks."
- Using functools.lru_cache on instance methods (caches self forever): leaks entire objects until evicted.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
