---
name: free-stuck-terminating-kubernetes-resources
description: "use this when a Pod, Namespace, custom resource or CRD remains Terminating. Identify blocked discovery, controller cleanup, admission failures or node loss before considering finalizer removal."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "kubernetes-finalizers, terminating, namespaces, apiservice, crds, pods"
  example-task: "A namespace is stuck after operator removal. Find the missing cleanup and clear it without orphaning resources."
---

# Free Kubernetes resources stuck in Terminating

## When to use

Confirm `metadata.deletionTimestamp` and elapsed grace time. Distinguish a stuck UID from a replacement with the same name. For a running workload with no deletion timestamp, inspect its rollout instead.

## Prerequisites

Use kubectl and jq with read access across the affected scope, controller logs and evidence about external resources. Require appropriate delete or patch rights for any intervention. Protect exported object data.

## Decision table

| Situation | Action |
| --- | --- |
| Pod with no finalizer | Check grace period, preStop, kubelet, node reachability and volume detach. Fence an unreachable node before replacement. |
| Namespace | Inspect `status.conditions` for discovery, content or finalizer failures, then `spec.finalizers`. |
| CRD | Inspect instances across namespaces, conversion webhooks and the custom controller. CRD deletion attempts to delete stored instances. |
| Ordinary object with a finalizer | Find the controller responsible for that exact key. Restore its reconciliation before manual cleanup. |

## Steps / commands

1. Check `kubectl config current-context`. Set `ns` to the affected namespace. Inspect conditions, recent events and unhealthy API services.

```sh
kubectl get namespace "$ns" -o json | jq '{spec,conditions:.status.conditions}'
kubectl get apiservice -o wide
kubectl get events -n "$ns" --sort-by=.metadata.creationTimestamp
```

2. For each unavailable APIService, inspect `kubectl describe apiservice "$api"`. Repair the backing Service, endpoints or CA bundle. Resolve discovery errors first. Inventory every listable namespaced type. Any failed list leaves the inventory incomplete.

```bash
types=$(kubectl api-resources --verbs=list --namespaced -o name) || exit 1
for type in $types; do
  kubectl get "$type" -n "$ns" -o name || exit 1
done
```

3. For each blocker inspect `kubectl -n "$ns" get "$obj" -o json` where `obj` is `resource/name`. Check owner references, finalizers and events. For a CRD, use `kubectl get crd "$crd" -o yaml` and `kubectl get "$crd" -A`. Restore the matching webhook and operator version until cleanup completes.
4. **Destructive last resort for an ordinary namespaced object only.** After documented manual cleanup and authorization, save a protected copy. Verify the one obsolete key at index 0. Bind the patch to that snapshot and key. Replace example values in `patch.json`.

```json
[
  {"op":"test","path":"/metadata/uid","value":"observed-uid"},
  {"op":"test","path":"/metadata/resourceVersion","value":"observed-version"},
  {"op":"test","path":"/metadata/finalizers/0","value":"example.test/cleanup"},
  {"op":"remove","path":"/metadata/finalizers/0"}
]
```

5. Run `kubectl -n "$ns" patch "$obj" --type=json --patch-file=patch.json --dry-run=server`. Recheck the target and remove only the dry-run flag to apply. A failed test requires a fresh inspection.

## Pitfalls

- `kubectl get all` omits many types. Never treat a forbidden list as empty. Namespace finalization uses `spec.finalizers` and the `/finalize` subresource. Forcing it can strand resources.
- Force-deleting a Pod removes its API record without proving the process stopped. Duplicate StatefulSet identities can corrupt shared data. Never strip storage protection to clear an unknown attachment.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
