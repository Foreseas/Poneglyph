# Implement graceful shutdown for HTTP servers on SIGTERM: background

## Notes
Load balancers and kube-proxy update endpoint lists asynchronously after `SIGTERM` is sent; a brief readiness-drain window prevents new requests from hitting a closing socket.

## Result format
Bounded graceful rolling restarts that minimize dropped in-flight requests and release resources cleanly before the orchestrator's `SIGKILL` deadline.

## Failure cases
- Long-lived WebSocket or SSE streams block shutdown indefinitely: track active streaming connections and send a close frame/cancel context once draining begins.
- Container still receives `SIGKILL` after 30 s: log per-phase shutdown timings to find which dependency hung.

## Sources (checked 2026-12-23)
- Kubernetes Documentation: Termination of Pods (https://kubernetes.io/docs/concepts/workloads/pods/pod-termination/)
- Go `net/http` `Server.Shutdown` Documentation (https://pkg.go.dev/net/http#Server.Shutdown)
