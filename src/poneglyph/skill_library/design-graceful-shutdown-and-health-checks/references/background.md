# Background, evidence and failure modes

Use when a process must **leave the serving path without dropping in-flight
work**, or when **health probes** decide restart vs traffic removal. Inputs
are how traffic reaches the process (Service/EndpointSlice, cloud LB, mesh,
direct), worst-case request or consumer-handler duration, probe periods and
thresholds, platform stop timeouts (`terminationGracePeriodSeconds`, ECS
`stopTimeout`, ALB `deregistration_delay`), and whether work is HTTP,
streaming, or queue-based. Produce: a **shutdown sequence** (fail ready →
wait for removal → stop accept → drain → exit), a **grace budget** that fits
preStop plus drain before SIGKILL, a **probe split** (startup / liveness /
readiness), LB/mesh drain alignment, and protocol drain signals
(`Connection: close`, HTTP/2 GOAWAY).

**Cross-skill ownership.** Retry spacing and deadlines are
`design-backoff-and-timeouts`. Bounded queues, reject-on-full, and CoDel are
`design-backpressure-and-bounded-queues`. Canary/progressive exposure of new
versions is `stage-progressive-rollouts`. Alerting on burn rates is
`design-slo-alerts`. Circuit breakers and bulkheads limit blast radius under
dependency failure but do not own pod stop sequences.
**This skill owns leaving the load balancer and finishing in-flight work
before exit**, plus the probe semantics that separate **restart** from
**stop sending traffic**.

## Knowledge that changes decisions

- **Graceful shutdown is ordered draining, not a faster kill.** An immediate
  exit that closes the listen socket immediately still loses requests if
  the load balancer or kube-proxy still targets the instance for seconds
  after delete (endpoint-removal race). The durable sequence is: mark
  not-ready / deregister → wait until new traffic stops → stop accepting
  → finish in-flight (and stop claiming new queue messages) → exit before
  the hard kill. Kubernetes starts the grace countdown when the Pod is
  deleted; `preStop` runs **before** SIGTERM and **counts against**
  `terminationGracePeriodSeconds` (default 30s). If preStop + app drain
  exceed the grace, the kubelet sends SIGKILL (Kubernetes Pod lifecycle;
  lab short grace / preStop budgets).

- **The endpoint-removal race is why preStop sleep and fail-ready exist.**
  On delete, the Pod becomes Terminating and EndpointSlice sets
  `ready=false` / `terminating=true`, but kube-proxy, cloud LBs, and
  clients learn that asynchronously. If the process exits (or stops
  listening) before that propagates, new requests hit a closed port →
  502/connection reset. Two complementary controls: (1) fail readiness
  immediately on shutdown so the next failed probe cycle removes the Pod
  from Service backends; (2) a short `preStop` sleep (often 5–15s) so
  SIGTERM is delayed until propagation likely finished. Size preStop to
  at least the observed LB/kube-proxy lag, or to
  `readiness periodSeconds × failureThreshold` if you rely on probe fail
  alone (Kubernetes endpoints termination tutorial; lab race vs
  preStop+fail-ready).

- **Size `terminationGracePeriodSeconds` from the critical path, not hope.**
  `grace ≥ preStop_delay + max_in_flight_duration + safety`. Payment,
  upload, and long-poll handlers routinely need more than 30s. Cloud LBs
  add their own drain: ALB/NLB `deregistration_delay.timeout_seconds`
  defaults to **300s**; ECS `stopTimeout` must cover app drain; align
  platform stop timeout ≥ deregistration wait you actually need, and do
  not set a 5s dereg delay on long-lived requests (AWS ELB target group
  attributes; lab grace formula).

- **Readiness, liveness, and startup answer different questions.**
  **Startup**: has init finished? Until it succeeds, liveness and
  readiness are held off — use it for slow boots instead of inflating
  liveness `initialDelaySeconds`. **Liveness**: should the **process** be
  restarted (deadlock, wedged event loop)? Failure → kubelet restart.
  **Readiness**: should this replica receive **new traffic**? Failure →
  remove from EndpointSlice; process keeps running. Mixing them causes
  either flapping restarts or traffic to broken pods (Kubernetes probes
  docs; lab readiness vs liveness actions).

- **Liveness probes that check dependencies cause cascading restarts.**
  Google SRE separates **process health** (“is the binary responding?”)
  for the scheduler from **service health** (“can it serve this class of
  requests now?”) for the load balancer. If every replica’s liveness
  calls the database and the DB is down, Kubernetes restarts the whole
  fleet into CrashLoopBackOff while the dependency is still down —
  capacity collapses and recovery thunders. Put dependency and overload
  checks on **readiness** (or fail ready and shed load); keep liveness
  cheap and local. Under overload, failing liveness makes cascading
  failure worse — prefer reject/degrade over restart (SRE book ch. 22;
  lab liveness+dependency cascade).

- **Protocol drain must close keep-alive and HTTP/2 reuse.** After stop-
  accept, existing connections can still deliver **new** requests unless
  the server signals otherwise: HTTP/1.1 `Connection: close` on responses
  (or disable keep-alive), HTTP/2 **GOAWAY**. RFC 9113 recommends a
  two-phase graceful GOAWAY: first with `last_stream_id = 2^31-1` and
  `NO_ERROR`, wait ≥1 RTT for in-flight stream creation, then a second
  GOAWAY with the real last stream id; finish streams ≤ that id, refuse
  higher. Envoy’s drain does Connection: close / GOAWAY and spreads
  proactive closes to avoid reconnect stampedes (RFC 9113 §6.8; Envoy
  draining; lab keep-alive and GOAWAY).

- **Queue and worker drain is stop-claim, not just process exit.** For
  consumers: stop polling/claiming, finish or checkpoint in-flight
  handlers, nack/requeue or leave unacked messages for other workers,
  then exit inside the grace window. Exiting with claimed-but-unfinished
  work causes duplicate processing or timeout-driven redelivery storms
  depending on the broker. Sidecars (service mesh) must not receive
  SIGTERM before the app finishes outbound calls — order matters
  (Kubernetes sidecar termination; lab consumer drain).

- **Idle keep-alive timeouts must be ordered: the side that opens
  connections must give up first.** A proxy or load balancer reuses
  connections to the app. If the app closes an idle connection sooner than
  the proxy's idle timeout, the proxy can send a request on a connection
  the app has just closed and the client gets a 502 (or a reset) that
  shows up as a trickle of errors, often most visible during deploys when
  traffic shifts. AWS recommends configuring the application's idle timeout
  larger than the load balancer's idle timeout (default 60 s on an ALB);
  Node's `server.keepAliveTimeout` defaults to 5 s, which is shorter than
  almost every proxy. nginx closes its own idle upstream connections after
  `keepalive_timeout` (default 60 s in the `upstream` context), so the app
  behind nginx needs more than that. Rule: app keep-alive timeout >
  proxy/LB idle timeout (and > the upstream keep-alive the proxy uses), with
  a margin of several seconds; verify each hop's value, not the defaults
  assumed.

- **A PodDisruptionBudget needs a selector that matches the pods.** `.spec.selector` is required and must match
  the Deployment's pod labels (use the same selector as the Deployment's
  `.spec.selector`); `minAvailable` or `maxUnavailable` (not both) limits
  voluntary evictions such as node drains. A PDB does not affect the
  rolling update of a Deployment itself (that is `maxUnavailable` and
  `maxSurge`); it covers node drains and autoscaler evictions. Check with
  `kubectl get pdb web -o yaml`: compare `status.expectedPods` and
  `disruptionsAllowed` with the intended policy (the default table view has
  no expected-pods column; zero allowed can be deliberate).

- **Rolling updates need capacity and PDB, not only a polite process.**
  `maxUnavailable` / `maxSurge` and PodDisruptionBudgets keep enough Ready
  replicas during voluntary drains. Graceful shutdown cannot help if the
  only Ready pod is the one terminating. Pair this skill’s drain sequence
  with rollout and disruption policy (`stage-progressive-rollouts` for
  exposure strategy).

## Method

1. **Map the traffic path** — Service/EndpointSlice only, cloud LB target
   group, mesh sidecar, or direct clients; note each hop’s deregistration
   or drain delay.
2. **Split probes** — startup for slow init; liveness = process-only;
   readiness = “safe to send new traffic” (dependencies you truly need,
   overload gate, and **false while draining**).
3. **Implement SIGTERM (or STOPSIGNAL) handler** — set draining flag →
   fail readiness → stop listeners / send Connection: close and GOAWAY →
   drain in-flight HTTP and stop-claim queues → flush telemetry → exit 0.
4. **Insert preStop delay** when LB/endpoint lag exceeds one readiness
   failure window; keep the hook a short sleep or local fail-ready call,
   not a long external workflow.
5. **Budget grace** — `terminationGracePeriodSeconds` (and ECS/ALB
   counterparts) ≥ preStop + worst in-flight + safety; load-test a real
   roll/scale-in and watch 5xx and SIGKILL.
6. **Align LB deregistration** — ALB/NLB delay covers long requests;
   confirm targets go `draining` → `unused` before instance stop.
7. **Verify with chaos** — delete one pod under traffic; confirm zero new
   requests after not-ready, in-flight success, no SIGKILL in logs.

## Failure modes

- **Exit on SIGTERM with no fail-ready / preStop** — LB still routes;
  clients see 502/reset during the endpoint lag window (lab race).
- **Grace < preStop + drain** — SIGKILL mid-request; partial writes,
  broken streams, unacked queue messages.
- **Liveness checks DB/cache/downstream** — dependency blip restarts the
  fleet; cascading overload on recovery (lab cascade).
- **Readiness never fails during drain** — Pod stays Ready until process
  death; Service keeps sending.
- **Keep-alive / H2 without close or GOAWAY** — new requests arrive on
  old connections after stop-accept intent (lab keep-alive).
- **Deregistration delay too small for long requests** — LB resets
  in-flight when delay expires; too large slows deploys.
- **Mesh sidecar stops before app** — outbound calls fail during drain;
  need sidecar shutdown order / hold.
- **Consumer exits while messages claimed** — duplicates or long
  visibility timeouts; stop-claim first (lab consumer).
- **Startup missing for slow JVM/legacy boot** — liveness kills during
  init; CrashLoopBackOff (lab startup budget).
- **PDB / maxUnavailable allows zero Ready** — polite drain of the last
  replica still outages the Service.

## Application rules

- Prefer **design-graceful-shutdown-and-health-checks** when the bug is
  *502s on deploy/scale-in, SIGKILL during roll, probe-driven restart
  storms, or keep-alive traffic after stop*.
- Prefer **design-backoff-and-timeouts** when the bug is *retry timing or
  deadline propagation*, not leaving the LB.
- Prefer **design-backpressure-and-bounded-queues** when the bug is
  *overload admission / queue bounds*, not process stop order.
- Prefer **stage-progressive-rollouts** when the bug is *how much traffic
  the new version gets*, not how an old replica drains.
- Prefer **design-circuit-breakers** / **design-bulkheads** when the bug
  is *isolating a bad dependency* while replicas stay Ready.

## References

Shutdown sequence, grace formula, probe matrix, LB delays, GOAWAY phases,
and ownership map: `references/graceful-shutdown-tables.md`.

## Sources

- Kubernetes — Pod lifecycle (termination, preStop, grace, SIGTERM/SIGKILL) —
  https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/
- Kubernetes — Container lifecycle hooks (preStop counts against grace) —
  https://kubernetes.io/docs/concepts/containers/container-lifecycle-hooks/
- Kubernetes — Pods and endpoint termination flow (ready/serving/terminating) —
  https://kubernetes.io/docs/tutorials/services/pods-and-endpoint-termination-flow/
- Kubernetes — Liveness, readiness, and startup probes —
  https://kubernetes.io/docs/concepts/workloads/pods/probes/
- Kubernetes — Configure liveness, readiness and startup probes —
  https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/
- Google SRE Book — Addressing cascading failures (process vs service health) —
  https://sre.google/sre-book/addressing-cascading-failures/
- AWS Elastic Load Balancing — Target group deregistration delay —
  https://docs.aws.amazon.com/elasticloadbalancing/latest/application/edit-target-group-attributes.html
- AWS ECS — Load balancer connection draining —
  https://docs.aws.amazon.com/AmazonECS/latest/developerguide/load-balancer-connection-draining.html
- RFC 9113 — HTTP/2 GOAWAY graceful shutdown —
  https://www.rfc-editor.org/rfc/rfc9113.html#section-6.8
- Envoy — Draining (Connection: close, GOAWAY, drain_listeners) —
  https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/operations/draining
