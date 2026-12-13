# Graceful-shutdown decision tables and counterexamples

Companion to `design-graceful-shutdown-and-health-checks`. Numbers follow
Kubernetes Pod lifecycle / probes, Google SRE process vs service health,
AWS ELB deregistration delay, RFC 9113 GOAWAY, and Envoy drain behaviour.
"Lab n" maps to checks in `labs/gs-lab/lab_graceful_shutdown.py` (36/36).

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Fail-ready → stop-accept → drain → exit; preStop vs endpoint lag; grace budget; probe split; LB deregistration alignment; Connection: close / GOAWAY; queue stop-claim | **this skill** |
| Retry spacing, jitter, deadline propagation | `design-backoff-and-timeouts` |
| Queue bounds, reject-on-full, CoDel, in-flight limits | `design-backpressure-and-bounded-queues` |
| Canary / progressive traffic shifting to a new version | `stage-progressive-rollouts` |
| Error-budget burn alerts | `design-slo-alerts` |
| Open-circuit on bad dependency while staying Ready | `design-circuit-breakers` |

## Shutdown sequence

| Step | Actor | Purpose |
| --- | --- | --- |
| 1. Mark draining / fail readiness | App (and/or delete → Terminating) | Stop *new* Service traffic ASAP |
| 2. Wait propagation | preStop sleep and/or probe failure window | Cover kube-proxy / LB / mesh lag |
| 3. SIGTERM (after preStop) | kubelet / runtime | App begins stop-accept |
| 4. Protocol drain | App / Envoy | `Connection: close`, HTTP/2 GOAWAY |
| 5. Finish in-flight; stop-claim queues | App | No SIGKILL mid-work |
| 6. Exit 0 before grace expires | App | Avoid SIGKILL |
| 7. SIGKILL if still running | kubelet | Hard deadline |

Invariant: fail-ready (or deregister) **before** stop-listen (lab order).

## Grace budget

| Symbol | Meaning |
| --- | --- |
| `preStop` | Hook duration (sleep or local work) before SIGTERM |
| `max_in_flight` | Worst request / handler / consumer processing time |
| `safety` | Probe lag, GC pause, telemetry flush slack |
| `grace` | `terminationGracePeriodSeconds` (K8s default **30**) |

`grace ≥ preStop + max_in_flight + safety` (lab formula). Example: preStop
5s, max request 20s, safety 5s → grace ≥ 30s; longer APIs need more.

## Probe matrix

| Probe | Question | On failure | May check dependencies? |
| --- | --- | --- | --- |
| Startup | Finished init? | Restart (after budget) | Optional; gates other probes |
| Liveness | Process wedged? | Restart container | **No** — local only |
| Readiness | Safe for new traffic? | Remove from endpoints | **Yes** — deps, overload, draining |

Worst-case time to leave Ready after app fails ready:
`periodSeconds × failureThreshold` (lab probe math).

## Endpoint conditions (Kubernetes)

| Condition | New traffic (legacy LB) | Notes |
| --- | --- | --- |
| `ready=true`, not terminating | Yes | Normal |
| Terminating | `ready` forced **false** (unless the Service sets `publishNotReadyAddresses`) | Compatible with old LBs; proxies may still route to `serving` and terminating endpoints when every available endpoint is terminating |
| `serving=true` while terminating | Drain-aware clients only | See endpoints tutorial |

## Load-balancer drain knobs

| Platform | Knob | Default (typical) | Role |
| --- | --- | --- | --- |
| Kubernetes Service | Readiness / EndpointSlice | n/a | Remove from kube-proxy |
| AWS ALB/NLB | `deregistration_delay.timeout_seconds` | **300** | Stop new; allow in-flight |
| AWS ECS | `stopTimeout` / `ECS_CONTAINER_STOP_TIMEOUT` | 30 | Must cover app drain |
| Envoy | `drain_listeners?graceful`, `--drain-time-s` | config | Connection: close / GOAWAY |

Do not set deregistration to ~5s when requests are long-lived (AWS ECS
draining docs).

## HTTP/2 GOAWAY phases (RFC 9113)

| Phase | `last_stream_id` | Action |
| --- | --- | --- |
| 1 | `2^31-1` | Warn peer; stop new streams soon |
| Wait | ≥1 RTT | Catch in-flight stream creation |
| 2 | Actual last seen | Refuse higher ids; finish ≤ last |

HTTP/1.1 analogue: `Connection: close` on responses; disable keep-alive
during drain (lab keep-alive / GOAWAY).

## Counterexamples (lab-backed)

| Anti-pattern | What breaks | Lab |
| --- | --- | --- |
| SIGTERM exit, no preStop / fail-ready | LB hits dead port during lag | race |
| Grace 15s with preStop 5 + drain 20 | SIGKILL mid-request | short grace |
| Liveness hits database | Fleet restart when DB down | cascade |
| Readiness stays true while draining | New traffic until death | (order / readiness) |
| Keep-alive without `Connection: close` | New req on old conn | keep-alive |
| Single GOAWAY with guessed last id | In-flight streams dropped | GOAWAY |
| Consumer exit while still claiming | Duplicates / timeout storms | consumer |
| No startup probe, slow boot | Liveness kill during init | startup |
| Deregistration 5s on upload API | LB cuts in-flight | (AWS docs) |
| preStop 55s with grace 60 and drain 10 | Hook alone burns the window | preStop+grace |

## Process vs service health (SRE)

| Check | Consumer | Failure action |
| --- | --- | --- |
| Process health | Scheduler / liveness | Restart task |
| Service health | Load balancer / readiness | Stop sending traffic |

Conflating them turns dependency or overload pain into restart storms
(SRE cascading failures; lab SRE split).

## Idle timeout ordering (which side closes first)

| Hop | Typical default | Requirement |
| --- | --- | --- |
| Client to ALB | ALB idle timeout 60 s | n/a |
| ALB to app | ALB closes idle target connections after its idle timeout (60 s) | app keep-alive timeout greater than 60 s, for example 65 s |
| nginx to app | upstream `keepalive_timeout` 60 s | app keep-alive greater than 60 s |
| App server defaults | Node `keepAliveTimeout` 5 s; many Python/Java servers a few seconds | raise explicitly; also keep `headersTimeout` above it where the server has one |

Symptom of a wrong order: sporadic 502/reset on idle-then-reused connections,
independent of deploys; deploys make it more visible. Test: hold a connection
idle for slightly more than the app timeout but less than the proxy timeout,
then send a request through the proxy; it must succeed.

## PodDisruptionBudget template

```yaml
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: web
spec:
  maxUnavailable: 1            # or minAvailable: 90%
  selector:                    # required; must match the pods' labels
    matchLabels:
      app: web                 # same labels as the Deployment's spec.selector
```

Check: `kubectl get pdb web -o yaml` shows `status.expectedPods` and
`disruptionsAllowed` as intended; a selector that matches no pods shows zero expected pods.
