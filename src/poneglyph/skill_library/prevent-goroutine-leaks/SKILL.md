---
name: prevent-goroutine-leaks
description: "Use this when Go services grow in goroutines and memory over time or tests hang. Covers context cancellation on every blocking operation, unbuffered channel sends with no receiver, ranging over channels nobody closes, time.After in loops, errgroup, and goleak in tests."
metadata:
  version: "1.0.1"
  tags: "goroutine-leak, go, context, channels, errgroup, goleak, concurrency"
  example-task: "Our Go API's goroutine count climbs from 200 to 50,000 over a day. Find and fix the leaks."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Prevent goroutine leaks

## Decision table

| Situation | Do |
| --- | --- |
| Goroutine sends a result the caller may abandon | buffered channel of size 1 or select on ctx.Done() |
| Worker loop | select { case <-ctx.Done(): return; case job := <-jobs: ... } |
| Fan-out with error handling | errgroup.WithContext; first error cancels the rest |
| Tests | go.uber.org/goleak VerifyNone / VerifyTestMain |

## Commands and code

```go
ch := make(chan result, 1) // caller may time out and never receive
go func() { ch <- doWork(ctx) }()
select { case r := <-ch: return r, nil; case <-ctx.Done(): return nil, ctx.Err() }
g, ctx := errgroup.WithContext(ctx)
for _, u := range urls { u := u; g.Go(func() error { return fetch(ctx, u) }) }
err := g.Wait()
// diagnose: curl localhost:6060/debug/pprof/goroutine?debug=2
```

## Pitfalls

- time.After inside a long-running select loop allocates a timer each iteration (fixed in Go 1.23 GC behavior, but use time.NewTimer and Reset for clarity).
- http.Response bodies not closed keep goroutines and connections alive.
- Closing a closed channel or sending on one panics, and closing a receive-only channel does not compile; by convention the sender owns close.
- Loop variable capture changed in Go 1.22 (per-iteration); older modules still need u := u.
