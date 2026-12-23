---
name: set-up-haproxy-graceful-drain-and-backend-probing
description: "use this when deploying or taking backend servers offline behind HAProxy without dropping active user requests by configuring `option httpchk`, `inter`/`fall`/`rise` thresholds, and runtime socket `set server ... state drain`. Not for TCP-only raw passthrough without health endpoints."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, haproxy, load-balancing, zero-downtime, deployment"
  example-task: "Configure HAProxy HTTP health checks with `fall 3 rise 2` and drain `app-02` cleanly via the Runtime API socket until `scur` hits 0 before restarting it."
---
# Set up HAProxy graceful drain and backend probing

## When to use / not
- Use on production HAProxy load balancers performing rolling backend deploys, maintenance drains, or automated failure isolation.
- Never kill a backend process abruptly while HAProxy still considers it `UP` (inflight requests fail with 502/503 until `fall x inter` expires).

## Steps
1. **Configure lightweight HTTP health probes with explicit expectations:** in the `backend` block, add `option httpchk`, `http-check send meth GET uri /readyz ver HTTP/1.1 hdr host internal.local`, and `http-check expect status 200` (probe `/readyz`, not heavy DB-mutating endpoints).
2. **Set tuned `inter`, `fall`, `rise`, and `slowstart` per server:** e.g. `server app1 10.0.1.10:8080 check inter 3s fall 3 rise 2 slowstart 30s` so transient 1-packet blips do not flap servers while newly recovered nodes warm up gradually.
3. **Enable the HAProxy Runtime API admin socket (`stats socket`):** configure `stats socket /run/haproxy/admin.sock mode 660 level admin expose-fd listeners` in `global` so deploy scripts can control server states without reloading HAProxy.
4. **Drain a server gracefully BEFORE deploying or stopping it:** run `echo 'set server bk_app/app1 state drain' | socat stdio /run/haproxy/admin.sock` (stops new unpinned connections while allowing in-flight requests AND existing sticky/persistent sessions to continue), monitor `scur` and bound sessions until drained or your drain deadline expires, then mark `state maint` and restart the app.
5. **Bring the node back cleanly after readiness passes:** once the restarted app serves `200 OK` on `/readyz`, run `set server bk_app/app1 state ready` and verify `UP` status and clean error rates before rolling to the next backend.

## Pitfalls
- Using `state maint` immediately instead of `state drain`—`maint` cuts off new requests and (with `shutdown-sessions`) kills active connections instead of draining them cleanly.
- Making `/readyz` fail whenever a non-critical external cache hiccups, causing HAProxy to mark EVERY backend `DOWN` simultaneously.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
