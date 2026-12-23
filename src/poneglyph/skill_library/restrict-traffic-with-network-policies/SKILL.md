---
name: restrict-traffic-with-network-policies
description: "Use this when Kubernetes workloads can talk to everything and you need segmentation. Covers default-deny ingress and egress, allowing DNS, namespace and pod selectors, the AND/OR selector trap, CNI support requirements, and testing policies."
metadata:
  version: "1.0.1"
  tags: "network-policy, kubernetes-networking, default-deny, egress, cni, segmentation, zero-trust"
  example-task: "Any pod in our cluster can reach the payments database. Add network policies so only the payments API can reach it, without breaking DNS."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Restrict traffic with network policies

## Decision table

| Situation | Do |
| --- | --- |
| Baseline | default-deny ingress and egress per namespace |
| Pods need DNS after egress deny | allow UDP and TCP 53 to kube-dns in kube-system |
| Allow a specific caller | ingress from podSelector (same ns) or namespaceSelector + podSelector in one element (AND) |
| Egress to external APIs | ipBlock CIDRs, or CNI-specific FQDN policies (Cilium) |

## Commands and code

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata: { name: db-from-api, namespace: payments }
spec:
  podSelector: { matchLabels: { app: payments-db } }
  policyTypes: [Ingress]
  ingress:
  - from:
    - namespaceSelector: { matchLabels: { kubernetes.io/metadata.name: payments } }
      podSelector: { matchLabels: { app: payments-api } }
    ports: [{ port: 5432 }]
```

## Pitfalls

- Two list items (- namespaceSelector, - podSelector) mean OR; one item with both keys means AND. A stray dash opens access.
- NetworkPolicies are silently ignored if the CNI does not implement them (e.g. plain flannel).
- Policies are additive allow-lists; there is no deny rule in the core API.
- Test with a throwaway pod: kubectl run tmp --rm -it --image=busybox -- nc -zv host port.
