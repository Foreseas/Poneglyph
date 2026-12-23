---
name: spread-pods-across-nodes-and-zones
description: "Use this when workloads should survive node or zone failures, or pods pile onto one node. Covers topologySpreadConstraints, pod anti-affinity, node affinity and taints/tolerations, PodDisruptionBudgets for drains, and the whenUnsatisfiable trade-off."
metadata:
  version: "1.0.1"
  tags: "topology-spread, pod-anti-affinity, kubernetes-scheduling, availability-zones, taints-tolerations, pdb, high-availability"
  example-task: "All 3 replicas of our API landed on one node and a node drain took the service down. Make placement and drains safe."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Spread pods across nodes and zones

## Decision table

| Situation | Do |
| --- | --- |
| Spread across zones and nodes | topologySpreadConstraints on topology.kubernetes.io/zone and kubernetes.io/hostname |
| Strict separation for small replica counts | required podAntiAffinity per hostname |
| Dedicated nodes (GPU, spot) | taint nodes, tolerate in the pod, plus nodeAffinity to attract |
| Voluntary disruptions | PodDisruptionBudget with minAvailable or maxUnavailable and a matching selector |

## Commands and code

```yaml
topologySpreadConstraints:
- maxSkew: 1
  topologyKey: topology.kubernetes.io/zone
  whenUnsatisfiable: ScheduleAnyway
  labelSelector: { matchLabels: { app: api } }
- maxSkew: 1
  topologyKey: kubernetes.io/hostname
  whenUnsatisfiable: DoNotSchedule
  labelSelector: { matchLabels: { app: api } }
```

## Pitfalls

- DoNotSchedule with too few zones or nodes leaves pods Pending; use ScheduleAnyway for soft goals, or minDomains to require a minimum number of domains.
- Spread constraints are evaluated at scheduling only; pods are not rebalanced later (use descheduler).
- A PDB with minAvailable equal to replicas blocks all drains.
- Tolerations alone do not attract pods to tainted nodes; add affinity.
