---
name: tune-nginx-upstream-keepalive-to-stop-port-exhaustion
description: "use this when an Nginx reverse proxy under high RPS hits `Cannot assign requested address` (ephemeral port exhaustion / TIME_WAIT buildup) because Nginx opens fresh TCP connections to upstreams instead of pooling keepalive connections (especially on Nginx <1.29.7 or when upstream keepalive is disabled). Not for client-facing `keepalive_timeout` only."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, nginx, networking, performance, http"
  example-task: "Configure `keepalive 64`, `proxy_http_version 1.1`, and `proxy_set_header Connection ''` on an Nginx upstream block to eliminate 502 port-exhaustion spikes."
---
# Tune Nginx upstream keepalive to stop port exhaustion

## When to use / not
- Use on any production Nginx reverse proxy forwarding significant HTTP/1.1 traffic to local or remote backend pools.
- Not for WebSocket upgrade locations where the `Connection: upgrade` header must be preserved (set `Connection $connection_upgrade` via a `map` block instead of clearing it unconditionally).

## Steps
1. **Confirm ephemeral port exhaustion on the proxy host:** filter sockets specifically by upstream destination IP:port (`ss -tan state time-wait dst <upstream_ip>:<port> | wc -l`), check `net.ipv4.ip_local_port_range` and local bind IP(s), and confirm `99: Cannot assign requested address` in Nginx error logs (a high global `TIME_WAIT` count alone does not prove exhaustion).
2. **Add `keepalive` to the `upstream` block (remember it is PER WORKER):** set `keepalive 64;` (or tune to backend capacity / `worker_processes`), plus `keepalive_requests 1000;` and `keepalive_timeout 60s;` so idle connections recycle cleanly without overwhelming backend `max_connections`.
3. **Ensure HTTP/1.1 and cleared `Connection` header (check Nginx version):** on Nginx <1.29.7 (or whenever overridden), explicitly set `proxy_http_version 1.1;` and `proxy_set_header Connection "";` inside the `location` block (note: starting in Nginx 1.29.7, HTTP/1.1 and upstream keepalive are enabled by default, so verify `nginx -V` and active effective config).
4. **Align upstream backend keepalive timeouts slightly HIGHER than Nginx's `keepalive_timeout`:** ensure the backend (e.g., Node.js/Go/Gunicorn/Envoy) keeps idle sockets open a few seconds longer than Nginx (e.g., backend 65s vs Nginx 60s) to avoid race-condition `upstream prematurely closed connection` 502 errors.
5. **Validate config, reload gracefully, and verify reused sockets per target:** run `nginx -t && nginx -s reload`, then filter `ss -tan dst <upstream_ip>:<port>` under load to confirm steady `ESTABLISHED` connections and a drop in per-target `TIME_WAIT` sockets.

## Pitfalls
- On Nginx <1.29.7, setting `keepalive 64;` in `upstream` while forgetting `proxy_http_version 1.1;` and `proxy_set_header Connection "";` (or overriding `Connection: close` on >=1.29.7), which silently disables upstream reuse.
- Setting `keepalive 500` on a 16-worker Nginx host against a backend that only accepts 1,000 total sockets (16 x 500 = 8,000 potential idle connections).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
