---
name: run-stateful-workloads-on-kubernetes
description: "Use this when running databases, queues or other stateful services in Kubernetes with StatefulSets. Covers stable identities and headless services, volumeClaimTemplates and storage classes, zone-bound volumes, ordered vs parallel pod management, PVC retention, backups, and when to use an operator or managed service."
metadata:
  version: "1.0.1"
  tags: "statefulset, persistent-volumes, kubernetes-storage, headless-service, operators, pvc, stateful"
  example-task: "We want to run a 3-node Redis cluster and PostgreSQL in our Kubernetes cluster. What do we need to get right?"
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Run stateful workloads on kubernetes

## Decision table

| Situation | Do |
| --- | --- |
| Database in production | an operator (CloudNativePG, Strimzi, etc.) or managed service before a hand-rolled StatefulSet |
| Stable network names | headless Service + StatefulSet (pod-0.svc.ns.svc.cluster.local) |
| Storage in multi-zone clusters | StorageClass with volumeBindingMode WaitForFirstConsumer |
| Scale down keeps data | PVCs persist; persistentVolumeClaimRetentionPolicy controls deletion (1.27+ beta) |

## Commands and code

```yaml
kind: StatefulSet
spec:
  serviceName: redis
  podManagementPolicy: Parallel
  volumeClaimTemplates:
  - metadata: { name: data }
    spec: { accessModes: [ReadWriteOnce], storageClassName: gp3, resources: { requests: { storage: 50Gi } } }
---
kind: StorageClass
volumeBindingMode: WaitForFirstConsumer
```

## Pitfalls

- EBS-like volumes are bound to one zone; a pod rescheduled to another zone cannot attach its volume.
- Changing volumeClaimTemplates of an existing StatefulSet is not allowed; resizing needs PVC edits with allowVolumeExpansion.
- Rolling updates restart pods one by one in reverse order and are not limited by PDBs (PDBs cover evictions); gate each step on readiness that reflects quorum health.
- Volume snapshots are not application-consistent backups for databases; use the database's backup tools.
