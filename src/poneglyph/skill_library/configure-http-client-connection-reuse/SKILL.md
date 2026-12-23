---
name: configure-http-client-connection-reuse
description: "Use this when an HTTP client in a service shows latency spikes, port exhaustion, TIME_WAIT buildup, stale connections or DNS changes not picked up. Covers sharing one client, pool sizes per host, keep-alive vs server idle timeouts, connection lifetime for DNS rotation, and per-language specifics."
metadata:
  version: "1.0.1"
  tags: "http-client, connection-pool, keep-alive, socket-exhaustion, dns-ttl, httpx, requests"
  example-task: "Our Python service creates a requests.get per call and sees 'cannot assign requested address' under load, plus ECONNRESET after idle periods. Fix the client setup."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Configure http client connection reuse

## Decision table

| Situation | Do |
| --- | --- |
| Per-request client creation | one long-lived client/session per process (requests.Session, httpx.Client, IHttpClientFactory, Go http.Client) |
| ECONNRESET after idle | client idle timeout lower than the server or load-balancer idle timeout (e.g. ALB 60s -> client 50s) |
| Backends behind changing DNS | cap connection lifetime (.NET PooledConnectionLifetime); Go's IdleConnTimeout only closes idle connections |
| High concurrency to one host | raise per-host pool (Go MaxIdleConnsPerHost default 2, requests pool_maxsize 10) |

## Commands and code

```python
import httpx
client = httpx.Client(timeout=httpx.Timeout(5.0, connect=2.0),  # keeps cookies: never share across end users
    limits=httpx.Limits(max_connections=100, max_keepalive_connections=20, keepalive_expiry=30))
# Go: &http.Transport{MaxIdleConns: 100, MaxIdleConnsPerHost: 50, IdleConnTimeout: 50 * time.Second}
# Go: always drain and close resp.Body or the connection is not reused
```

## Pitfalls

- In Go, not reading the body to EOF before Close prevents reuse; io.Copy(io.Discard, resp.Body).
- Retrying non-idempotent requests on a reused connection that was closed by the server can duplicate POSTs.
- requests has no default timeout; every call needs one.
- Pool sizing must match downstream capacity; a huge pool just moves the queue to the server.
