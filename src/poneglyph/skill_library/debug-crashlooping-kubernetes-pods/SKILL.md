---
name: debug-crashlooping-kubernetes-pods
description: "Use this when a Kubernetes pod is in CrashLoopBackOff, Error, OOMKilled, ImagePullBackOff or Pending. Covers the triage order (describe, events, previous logs), exit codes, OOM vs limits, failing probes, missing config, ephemeral debug containers, and scheduling failures."
metadata:
  version: "1.0.1"
  tags: "kubernetes, crashloopbackoff, oomkilled, kubectl-debug, pod-troubleshooting, exit-codes, pending-pods"
  example-task: "After a deploy, pods of the api deployment are in CrashLoopBackOff and the logs are empty. Find the cause."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Debug crashlooping kubernetes pods

## Decision table

| Situation | Do |
| --- | --- |
| CrashLoopBackOff | kubectl logs --previous; describe for Last State exit code |
| Exit 137 | SIGKILL; OOMKilled if Last State reason says so (limit too low or leak) |
| Exit 143 | SIGTERM from the kubelet (failed liveness probe, eviction, rollout) |
| Liveness probe failing during startup | add startupProbe instead of long initialDelaySeconds |
| Pending | describe events: insufficient resources, taints, PVC binding, node selectors |

## Commands and code

```bash
kubectl describe pod api-7d9 | sed -n '/State:/,/Events:/p'
kubectl logs api-7d9 --previous --all-containers
kubectl get events --sort-by=.lastTimestamp | tail -20
kubectl debug -it api-7d9 --image=busybox:1.36 --target=api
kubectl get pod api-7d9 -o jsonpath='{.status.containerStatuses[0].lastState}'
```

## Pitfalls

- Empty logs often mean the process died before logging (bad command, missing file, permission); check describe for the error message and exit code 127/126.
- Distroless images have no shell; use kubectl debug with --target to share the process namespace.
- CrashLoopBackOff delays grow up to 5 minutes; deleting the pod resets it for faster iteration.
- Config from a missing ConfigMap key or Secret shows as CreateContainerConfigError, not a crash.
