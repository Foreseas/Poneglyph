---
name: handle-async-cancellation
description: "Use this when adding timeouts or cancellation to async code, or debugging work that keeps running after a timeout, leaked connections, hung shutdowns or swallowed cancellations: Python asyncio, JavaScript AbortController and fetch, Go context, .NET CancellationToken. Covers cooperative cancellation, CancelledError being swallowed by bare except, TaskGroup and asyncio.timeout vs gather and wait_for, lost fire-and-forget tasks, threads that cannot be cancelled, cleanup that is itself cancelled, and Promise.race timeouts that leak work."
metadata:
  version: "0.1.0"
  tags: "cancellation, timeout, asyncio, cancellederror, taskgroup, asyncio-timeout, wait-for, gather, abortcontroller, abortsignal, fetch-timeout, go-context, context-cancel, cancellationtoken, operationcanceledexception, structured-concurrency, graceful-shutdown, leaked-tasks"
  requires: "code-reading"
  example-task: "An asyncio handler wraps asyncio.gather of three backend calls in wait_for(..., 2); after timeouts the calls keep running, DB connections leak and workers hang at shutdown; each call has a bare except that logs."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  sources: "Python asyncio docs (Task cancellation, TaskGroup, timeout, create_task reference warning), MDN AbortController and AbortSignal.timeout/any, Go context package docs, .NET cancellation docs"
  not-checked: "Trio and AnyIO specifics; browser support tables beyond MDN baseline notes"
---

# Handle async cancellation

Inputs: language and runtime version, where timeouts are set, what each
operation holds (connections, locks, temp files, transactions), and how the
process shuts down. Output: one deadline per request passed down, cleanup that
runs, and tests that cancel mid-operation.

## Primitives

| Runtime | Cancel / deadline | Error to let through | Notes |
| --- | --- | --- | --- |
| Python 3.11+ | `asyncio.timeout()`, `TaskGroup` | `CancelledError` (BaseException since 3.8) | prefer over `wait_for` + `gather` |
| JavaScript | `AbortController`, `AbortSignal.timeout(ms)`, `AbortSignal.any([...])` | `signal.reason` (`AbortError` / `TimeoutError` DOMException by default, any value if `abort(reason)` was used) | pass `signal` to fetch and every child |
| Go | `context.WithTimeout`, always `defer cancel()` | `context.Canceled`, `DeadlineExceeded` via `errors.Is` | `context.WithoutCancel` (1.21) for cleanup, then wrap it in `WithTimeout` and `defer cancel()` |
| .NET | `CancellationTokenSource.CancelAfter`, linked tokens | `OperationCanceledException` (incl. TaskCanceledException) | pass the token to every async API |

## Rules

- Cancellation is cooperative everywhere: it only stops code that checks or awaits a cancellable call. A promise, a thread pool job (`run_in_executor`, `Task.Run` without a token) or a blocking C call keeps running after the caller gave up.
- Never swallow the cancel signal: bare `except:`, `except BaseException`, `catch (e) {}`, `catch (Exception)` around awaits must re-raise cancellation. In Python check `except asyncio.CancelledError: ...; raise`.
- One deadline per request, created at the edge and passed down; inner timeouts only shorter. Do not stack independent timeouts that outlive the caller.
- Python: when one child raises, `gather` leaves the siblings running while `TaskGroup` cancels them; cancelling `gather` itself cancels unfinished children, and a child's own cancellation does not cancel the group. Keep a reference to every `create_task` result (the loop holds only weak references) or use a TaskGroup.
- `Promise.race([work, timeout])` only stops waiting; abort the work with a signal and clear the timer.
- Cleanup must survive cancellation: release resources in `finally` / `defer` / `using`; an `await` inside `finally` can be cancelled again, so keep it short, bounded by its own small timeout, and prefer context managers that close synchronously.
- Database work: a cancelled client call may leave the server query running; use statement timeouts or the driver's server-side cancel, and roll back the transaction. Cancelling during COMMIT leaves the outcome unknown: check durable state or use an idempotency key before retrying a write.
- Shutdown: stop accepting work, cancel outstanding tasks with a grace period, await them, then close pools; log tasks that did not finish.

## Verify

- Test: start the operation, cancel at each await point (fake backend that blocks), assert resources are released, no task beyond the baseline remains (compare `asyncio.all_tasks()` with a set taken before; it includes the test's own task; or a goroutine leak checker), and the error is the cancellation type for outside cancellation but `TimeoutError` when `asyncio.timeout()` expired.
- Load test with timeouts firing: open connections and in-flight backend calls must drop back to baseline.

## Pitfalls

- Logging and continuing after `CancelledError`, which makes shutdown hang.
- `asyncio.shield` used to protect work that then outlives the request with nobody awaiting it.
- Storing a Go context in a struct or reusing a cancelled context for retries.
- Forgetting to remove abort event listeners, leaking closures on long-lived signals.
