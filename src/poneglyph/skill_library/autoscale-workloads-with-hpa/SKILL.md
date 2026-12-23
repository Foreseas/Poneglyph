---
name: autoscale-workloads-with-hpa
description: "Use this when configuring Kubernetes Horizontal Pod Autoscaler or KEDA. Covers CPU utilization relative to requests, custom and external metrics, scaling behavior stabilization windows, min replicas for availability, interaction with cluster autoscaler, and queue-based scaling."
metadata:
  version: "1.0.1"
  tags: "hpa, autoscaling, keda, kubernetes, scaling-behavior, custom-metrics, cluster-autoscaler"
  example-task: "Our HPA scales on CPU 50% but pods flap between 3 and 12 replicas, and queue workers never scale. Fix autoscaling."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Autoscale workloads with hpa

## Decision table

| Situation | Do |
| --- | --- |
| CPU-bound web | HPA on CPU utilization (percent of requests); requests must be set realistically |
| Queue workers | KEDA ScaledObject on queue length/lag, can scale to zero |
| Flapping | behavior.scaleDown.stabilizationWindowSeconds 300 and policies limiting percent per minute |
| Latency-sensitive spikes | higher minReplicas, faster scaleUp policies; nodes take minutes to add |

## Commands and code

```yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata: { name: api }
spec:
  scaleTargetRef: { apiVersion: apps/v1, kind: Deployment, name: api }
  minReplicas: 3
  maxReplicas: 30
  metrics: [{ type: Resource, resource: { name: cpu, target: { type: Utilization, averageUtilization: 60 } } }]
  behavior:
    scaleDown: { stabilizationWindowSeconds: 300, policies: [{ type: Percent, value: 20, periodSeconds: 60 }] }
```

## Pitfalls

- HPA utilization is relative to requests, not limits; no CPU request means no CPU scaling.
- HPA and VPA on the same resource metric fight each other.
- Setting replicas in the Deployment manifest makes each apply reset the HPA's count; omit it when HPA manages the workload.
- Memory is a poor scaling signal for apps that do not release memory.
