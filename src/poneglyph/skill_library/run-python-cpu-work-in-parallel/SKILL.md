---
name: run-python-cpu-work-in-parallel
description: "use this when CPU-bound Python loops need several cores. Choose ProcessPoolExecutor, handle spawn and forkserver start methods, batch picklable work and avoid excessive native threads or queued results."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "python-multiprocessing, process-pool, pickling, parallelism, oversubscription"
  example-task: "Parallelize a CPU-heavy batch job on Linux and Windows without pickling failures or exhausting memory."
---

# Run Python CPU work in parallel

## When to use

Profile a serial baseline first. Use processes for substantial independent Python work on a conventional GIL-enabled interpreter. For blocking I/O or native kernels that release the GIL, benchmark threads before paying serialization costs.

## Prerequisites

Use CPython 3.11+ and a real importable module. Measure allocated CPU quota, affinity, per-worker memory and native thread counts. Size workers for the smallest capacity constraint, including simultaneous service replicas.

## Decision table

| Situation | Action |
| --- | --- |
| Portable start across platforms | Explicit `spawn` avoids inheriting live parent state. Windows and macOS default to spawn. |
| POSIX upgrade to Python 3.14 | Expect `forkserver` on supported systems such as Linux. Inspect the active choice. Do not rely on inherited globals or implicit fork. |
| Tiny uniform tasks | Batch with `chunksize` to amortize IPC. For highly variable runtimes, use smaller chunks or bounded `submit` plus `as_completed`. |
| Bulk arrays | Pass ranges and attach a read-only memory map in an initializer. Avoid sending the full array with every call. |

## Steps / commands

1. Run `python -c "import multiprocessing as m; print(m.get_start_method(), m.get_all_start_methods())"`. On Python 3.13+ `os.process_cpu_count()` reflects CPUs usable by the process, but still check fractional container quotas and memory.
2. Save as `cpu_job.py`. Workers must be importable at module scope. Use a protected entry point and return small results. Bound outstanding input explicitly on versions before 3.14.

```python
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from multiprocessing import get_context
from time import perf_counter
import sys

def compute(seed):
    return sum((i * seed) % 1009 for i in range(50000))

def parallel(items, workers):
    with ProcessPoolExecutor(workers, mp_context=get_context("spawn")) as pool:
        if sys.version_info >= (3, 14):
            return sum(pool.map(compute, items, chunksize=4, buffersize=2 * workers))
        source, total = iter(items), 0
        while batch := list(islice(source, 32 * workers)):
            total += sum(pool.map(compute, batch, chunksize=4))
        return total

if __name__ == "__main__":
    items = range(1, 401)
    t0 = perf_counter()
    expected = sum(map(compute, items))
    t1 = perf_counter()
    actual = parallel(items, workers=2)
    t2 = perf_counter()
    if actual != expected: raise RuntimeError("parallel result differs")
    print("serial", t1 - t0, "parallel", t2 - t1, "result", actual)
```

3. Run `python cpu_job.py`. For native dependencies on POSIX test `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python cpu_job.py` before imports. Check the actual backend. Worker count × native threads per worker can exceed available cores.
4. Benchmark one, two and more workers on representative data. Include cold pool startup and serialization. For repeated jobs measure a reused pool separately. Compare peak resident memory and output ordering as well as elapsed time.

## Pitfalls

- Lambdas, nested functions, open connections and REPL-defined workers commonly fail pickling. Never unpickle untrusted input. Open per-worker resources in an initializer.
- `map` yields in input order. A slow early chunk can stall consumption. Python 3.14 adds `buffersize`. It bounds pending chunk submissions here. Memory also depends on each chunk’s byte size. Windows caps ProcessPoolExecutor at 61 workers.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
