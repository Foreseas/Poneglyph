"""Do the same slow read for many files with a few threads, and hand out the results in the caller's order.

The first read of a file is slow, above all where a virus scanner checks each file it has not seen: on Windows a
never-read copy of the library took about 17 seconds file by file and 3 seconds with eight threads.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import Any, Callable, Iterable, Iterator

__all__ = ["read_ahead"]

WORKERS = 8
FEW = 32  # fewer items are not worth the threads


@contextmanager
def read_ahead(work: Callable[[Any], Any], items: Iterable[Any]) -> Iterator[Callable[[Any], Any]]:
    """Gives a function that returns work(item), or raises what work(item) raised.

    So a caller that asks in its usual order meets the same results and the same first error as without threads.
    Work that nobody asks for is dropped, and all threads have ended when the block is left, also after an error."""
    items = list(items)
    if len(items) < FEW:
        yield work
        return
    from concurrent.futures import ThreadPoolExecutor  # only here: a plain search never needs it
    pool = ThreadPoolExecutor(WORKERS)
    try:
        jobs = {item: pool.submit(work, item) for item in items}

        def result(item: Any) -> Any:
            job = jobs.pop(item, None)  # asked again (on Windows "A.md" and "a.md" are equal paths): work again
            return job.result() if job else work(item)
        yield result
    finally:
        pool.shutdown(wait=True, cancel_futures=True)
