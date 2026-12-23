---
name: implement-graceful-shutdown-for-http-servers-on-sigterm
description: "use this when configuring an HTTP API or web service to drain in-flight requests cleanly on SIGTERM/SIGINT during container restarts, rolling deploys, or Kubernetes pod termination without dropping client connections. Not for batch cron jobs."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, http, containers, kubernetes, reliability, signals"
  example-task: "Rolling deploys drop 1–2 % of active API requests with 502 Bad Gateway because the server exits immediately on SIGTERM."
---
# Implement graceful shutdown for HTTP servers on SIGTERM

## When to use / not
- Use for any stateful or stateless HTTP/gRPC server deployed behind a load balancer, reverse proxy, or container orchestrator.
- Not for one-shot CLI scripts or offline batch workers without network listeners.

## Steps
1. Register a single-shot signal handler for `SIGTERM` and `SIGINT`, **start the overall shutdown deadline clock immediately before waiting**, and set the readiness flag to `false`.
2. Budget **all stages** (`preStop` hook + endpoint propagation wait + HTTP drain + telemetry/DB flush) inside one `terminationGracePeriodSeconds` envelope: fail `/readyz` while keeping `/livez` healthy and bound the propagation delay (e.g., 2–5 s).
3. Stop accepting new connections and initiate a **bounded** server drain (`server.Shutdown(ctx)` in Go, `server.close()` + idle-connection close in Node, `uvicorn` graceful timeout) and test a stalled streaming/SSE client to confirm it terminates cleanly when the drain budget expires.
4. Bound every stage (drain, flush, pool close) under the single deadline started at step 1, keeping the sum strictly shorter than `terminationGracePeriodSeconds` (e.g., 25 s total budget inside a 30 s grace period) so exit occurs cleanly before `SIGKILL`.
5. After HTTP draining completes, flush telemetry/logs and close database connection pools, message consumers, and file handles in reverse dependency order, then exit with code `0`.

## Pitfalls
- Running the server via a shell wrapper (`sh -c app`) as PID 1 without `exec`, which swallows `SIGTERM` instead of forwarding it to the app.
- Closing the database pool before in-flight HTTP handlers have finished executing their queries.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
