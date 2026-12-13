---
name: design-graceful-shutdown-and-health-checks
description: "Drain in-flight work and leave the load balancer before process exit so deploys stop returning 502s: fail readiness and add a preStop sleep so endpoint and LB lag cannot hit a dead port, size terminationGracePeriodSeconds as preStop plus longest request plus margin, handle SIGTERM by refusing new work then finishing in-flight work, split startup, liveness (process-only) and readiness probes, make the app's keep-alive timeout longer than the proxy or LB idle timeout, align ALB deregistration delay, send Connection: close or HTTP/2 GOAWAY while draining, stop queue consumers claiming, and give PodDisruptionBudgets a selector that matches the pods."
metadata:
  version: "1.0.4"
  tags: "graceful-shutdown, connection-draining, SIGTERM, SIGKILL, terminationGracePeriodSeconds, termination-grace-period, preStop, pre-stop-hook, pod-termination, kubernetes-shutdown, endpoint-removal-race, EndpointSlice, kube-proxy-lag, readiness-probe, liveness-probe, startup-probe, health-checks, health-probes, cascading-restarts, process-health-vs-service-health, lame-duck, deregistration-delay, deregistration_delay, alb-drain, elb-connection-draining, keep-alive-drain, connection-close, GOAWAY, http-2-graceful-shutdown, envoy-drain, nginx-quit, in-flight-requests, queue-consumer-drain, stop-claiming, PodDisruptionBudget, rolling-update-drain"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Deployment rolls with default terminationGracePeriodSeconds 30; users see 502s for a few seconds each deploy. Design fail-ready + preStop delay covering EndpointSlice/LB lag, SIGTERM handler that stops listen then drains in-flight HTTP and queue consumers, probe split (liveness process-only, readiness with dependencies and drain flag), grace period math, ALB deregistration_delay alignment, and Connection: close / GOAWAY on keep-alive connections."
  resources: "references/graceful-shutdown-tables.md, references/background.md"
  status: "verified"
  verified-by: "AWS ALB attributes, Kubernetes PDB and disruptions docs, nginx upstream module docs and Node http docs read 2026-12-12; earlier lab runs for the shutdown sequence; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "keep-alive defaults of servers other than Node and nginx; ECS stopTimeout and mesh drain behaviour not re-read"
---
# Design graceful shutdown and health checks

Use when a process must leave the serving path without dropping in-flight work (users see 502s for a few seconds on every deploy or scale-in), or when health probes decide restart versus traffic removal. Inputs: how traffic reaches the process (Service/EndpointSlice, cloud LB, nginx or mesh proxy, direct), worst-case request or consumer-handler duration, probe periods and thresholds, platform stop timeouts (`terminationGracePeriodSeconds`, ECS `stopTimeout`, ALB `deregistration_delay`), idle timeouts of each hop, whether work is HTTP, streaming or queue-based. Output: shutdown sequence, grace budget, probe split, keep-alive timeout ordering, disruption budget, drain signals, verification.

## Decision rules

- Shutdown is ordered draining: mark not-ready, wait until new traffic stops, stop accepting, finish in-flight (and stop claiming queue messages), exit before SIGKILL. Kubernetes starts the grace countdown at deletion; `preStop` runs before SIGTERM and counts against `terminationGracePeriodSeconds` (default 30 s).
- The endpoint-removal race: EndpointSlice, kube-proxy, LB and clients learn of termination asynchronously. Fail readiness on SIGTERM and add a short `preStop` sleep (often 5 to 15 s; at least the observed lag, or `periodSeconds x failureThreshold`) so the port stays open until traffic has moved.
- Grace budget: `terminationGracePeriodSeconds >= preStop + longest in-flight request + margin`. Payment, upload and long-poll handlers often need more than 30 s. ALB/NLB `deregistration_delay` defaults to 300 s: lower it deliberately, but not below your longest request; ECS `stopTimeout` must cover the drain.
- Idle timeout order: the app's keep-alive (idle) timeout must be longer than the idle timeout of every proxy or LB in front of it (ALB 60 s default, nginx upstream `keepalive_timeout` 60 s default), with a margin; Node's default is 5 s. If the app closes first, the proxy reuses a dead connection and returns 502 on a trickle of requests, most visibly during deploys. Set it explicitly per hop and test an idle-then-reused connection.
- Probes: startup covers slow init; liveness is process-only (never dependencies: a database outage would restart the whole fleet); readiness gates new traffic, includes needed dependencies and overload, and is false while draining.
- Protocol drain: HTTP/1.1 `Connection: close` on responses during drain; HTTP/2 two-phase GOAWAY (first with last stream id 2^31-1, wait at least one round trip, then the real id; RFC 9113).
- Queue consumers: stop claiming first, finish or checkpoint in-flight work, nack or leave unacked for others, exit within grace. Mesh sidecars must outlive the app's outbound calls.
- PodDisruptionBudget (node drains and evictions; Deployment rolling updates are limited by `maxUnavailable`/`maxSurge`, not by a PDB): `.spec.selector` is required and must match the pods' labels (the Deployment's selector), plus `minAvailable` or `maxUnavailable`. A PDB whose selector matches no pod protects nothing. Verify with `kubectl get pdb web -o yaml` (status shows `expectedPods`, `currentHealthy`, `disruptionsAllowed`) against the intended policy; zero allowed disruptions can be deliberate. Graceful shutdown cannot help if the only Ready pod is the one terminating.
- Use `readinessProbe` timing that agrees with the app: preStop runs before SIGTERM, so if the app only fails readiness after SIGTERM, a preStop sleep does not cover that window. Start the drain (fail readiness) from the preStop hook itself, then sleep.
- Verify the process actually receives SIGTERM: use an exec-form entrypoint or forward signals, and test the built image, not the source.

## Tests that must exist

- Delete one pod under steady load: zero errors, no new requests after not-ready, in-flight requests succeed, no SIGKILL in the logs.
- Idle-connection test: with the correct order (app keep-alive longer than the proxy's), hold a connection idle past the proxy's timeout; the next request must not 502. Add a deliberately misconfigured regression run (app shorter than proxy) to prove the test can fail.
- Grace arithmetic checked against a request at the worst-case duration; a roll or scale-in load test watches 5xx.
- Liveness stays green with the database down; readiness goes red.
- PDB check: selector matches the Deployment's pods, allowed disruptions above zero.

Done when a rolling deploy and a node drain under load produce no 5xx, each hop's timeout order is written down, and probe semantics are split.

## Boundaries

Evidence, GOAWAY phases, probe matrix, timeouts and a PDB template: [background](references/background.md), [tables](references/graceful-shutdown-tables.md). Retry timing is design-backoff-and-timeouts; queue bounds are design-backpressure-and-bounded-queues; exposure of new versions is stage-progressive-rollouts.
