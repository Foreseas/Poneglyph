---
name: set-go-http-server-timeouts
description: "Use this when running Go net/http servers or clients in production. Covers the zero-value defaults that never time out, ReadHeaderTimeout against Slowloris, ReadTimeout/WriteTimeout/IdleTimeout, http.TimeoutHandler, per-request context deadlines, client Timeout, and graceful Shutdown."
metadata:
  version: "1.0.1"
  tags: "go-http, net-http, timeouts, slowloris, graceful-shutdown, golang, http-server"
  example-task: "Our Go service uses http.ListenAndServe and http.Get; connections pile up and a slow client attack exhausted file descriptors. Configure timeouts."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Set go http server timeouts

## Decision table

| Situation | Do |
| --- | --- |
| Server | http.Server with ReadHeaderTimeout, ReadTimeout, WriteTimeout, IdleTimeout set |
| Per-handler limits | http.TimeoutHandler or context.WithTimeout inside handlers |
| Client | custom http.Client{Timeout: ...} and Transport timeouts; never http.DefaultClient |
| Shutdown | srv.Shutdown(ctx) on SIGTERM with a deadline |

## Commands and code

```go
srv := &http.Server{
    Addr:              ":8080",
    Handler:           mux,
    ReadHeaderTimeout: 5 * time.Second,
    ReadTimeout:       30 * time.Second,
    WriteTimeout:      30 * time.Second,
    IdleTimeout:       120 * time.Second,
}
client := &http.Client{Timeout: 10 * time.Second}
ctx, stop := signal.NotifyContext(context.Background(), syscall.SIGTERM); defer stop()
go srv.ListenAndServe(); <-ctx.Done()
sctx, cancel := context.WithTimeout(context.WithoutCancel(ctx), 10*time.Second); defer cancel(); srv.Shutdown(sctx)
```

## Pitfalls

- http.ListenAndServe sets no server timeouts; http.Get uses DefaultTransport (dial and TLS handshake bounded) but the Client has no overall timeout.
- WriteTimeout kills long streaming responses (SSE); set per-route deadlines with http.ResponseController (Go 1.20+).
- Shutdown does not wait for hijacked connections (WebSockets); track them yourself.
- Shutdown with an already-cancelled context returns immediately; give it a fresh timeout context.
