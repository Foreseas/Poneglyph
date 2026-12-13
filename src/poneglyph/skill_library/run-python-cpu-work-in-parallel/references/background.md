# Run Python CPU work in parallel: result format and failure cases

## Result format

Return interpreter and start method, worker and native thread counts, batch size, peak memory, median serial/parallel time and speedup. Verify equality across repeated runs and a fixture that raises in a worker. For floating-point reductions use a documented tolerance.

## Failure cases

- On `BrokenProcessPool` check initializer errors, native crashes and out-of-memory kills. Discard the pool, reduce pressure and retry only idempotent work. Iterate results to surface worker exceptions.
- If work hangs, ensure workers never call executor or Future methods on their pool. For poor speedup, shrink payloads, change chunk size or keep the faster serial implementation.

## Sources

- [CPython 3.14 executor defaults, buffering and restrictions](https://docs.python.org/3.14/library/concurrent.futures.html)
- [CPython 3.14 process start methods](https://docs.python.org/3.14/library/multiprocessing.html)
- [Python 3.13 CPU availability](https://docs.python.org/3.13/library/os.html)
- [Pickle safety and importable objects](https://docs.python.org/3.14/library/pickle.html)
- [OpenBLAS runtime thread controls](https://www.openmathlib.org/OpenBLAS/docs/runtime_variables/)
