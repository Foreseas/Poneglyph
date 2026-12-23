---
name: configure-reverse-proxy-timeouts
description: "Use this when requests through nginx, Envoy, HAProxy, ALB or a CDN fail with 502, 504, 499 or connection resets, or uploads and long requests are cut. Covers the timeout chain (client, LB, proxy, app, DB), keep-alive ordering, body size limits, buffering, and which side logs what."
metadata:
  version: "1.0.1"
  tags: "reverse-proxy, nginx, timeouts, 502, 504, keepalive, load-balancer"
  example-task: "Users see random 502s behind ALB -> nginx -> gunicorn and large uploads fail with 413. Fix the timeouts and limits."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 14/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Configure reverse proxy timeouts

## Decision table

| Situation | Do |
| --- | --- |
| Random 502 after idle | upstream keep-alive timeout must exceed the proxy's (gunicorn keepalive > nginx keepalive_timeout to upstream > ...); for ALB, app idle timeout > ALB idle timeout (60s) |
| 504 on long requests | raise proxy_read_timeout only for that location, or make the endpoint async |
| 413 | client_max_body_size (nginx default 1m) and app limits |
| 499 in nginx | client closed first; check client or upstream timeouts |

## Commands and code

```nginx
location /api/ {
  proxy_pass http://app;
  proxy_http_version 1.1;
  proxy_set_header Connection "";
  proxy_connect_timeout 5s;
  proxy_read_timeout 60s;   # max gap between two reads, not the whole response
  client_max_body_size 50m;
}
upstream app { server 127.0.0.1:8000; keepalive 32; }
```

## Pitfalls

- Timeouts should shrink inward: outer layers wait longest, inner layers give up first, so errors are reported by the layer that knows why.
- nginx upstream keepalive needs HTTP/1.1 to the upstream (proxy_http_version 1.1, the default since 1.29.7) and an empty Connection header.
- Raising every timeout to 10 minutes hides stuck requests and exhausts workers.
- Retries at the proxy (proxy_next_upstream) can repeat non-idempotent POSTs; restrict to idempotent methods.
