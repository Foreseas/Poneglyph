---
name: debug-kubernetes-dns-resolution
description: "Use this when pods have slow or failing DNS lookups, intermittent 5-second delays, or cannot resolve external names. Covers ndots:5 search-path expansion, trailing dots, CoreDNS scaling and caching, NodeLocal DNSCache, conntrack races on UDP, and debugging with dig from a pod."
metadata:
  version: "1.0.1"
  tags: "kubernetes-dns, coredns, ndots, dns-latency, nodelocal-dnscache, conntrack, service-discovery"
  example-task: "Calls from our pods to api.stripe.com take an extra 5 seconds sometimes, and DNS QPS on CoreDNS is huge. Fix DNS."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 17/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Debug kubernetes dns resolution

## Decision table

| Situation | Do |
| --- | --- |
| External names looked up via search domains | use FQDN with trailing dot or lower ndots via dnsConfig |
| Intermittent 5s delays | conntrack race on parallel A/AAAA UDP queries: NodeLocal DNSCache or single-request-reopen (glibc) |
| CoreDNS overloaded | scale replicas/autoscaler, enable cache, NodeLocal DNSCache |
| Debug | run a pod with dig, check /etc/resolv.conf and query timing |

## Commands and code

```yaml
spec:
  dnsConfig:
    options:
    - name: ndots
      value: "2"
# kubectl run dnsutils --rm -it --image=registry.k8s.io/e2e-test-images/jessie-dnsutils:1.3 -- bash
# cat /etc/resolv.conf; dig +search api.stripe.com; dig api.stripe.com.
```

## Pitfalls

- With ndots:5, api.stripe.com (2 dots) is first tried as api.stripe.com.<ns>.svc.cluster.local etc., multiplying queries.
- Alpine/musl resolvers handle search domains and options differently from glibc; single-request-reopen does not apply.
- Apps that cache DNS indefinitely (JVM networkaddress.cache.ttl=-1) never see endpoint changes; set a finite networkaddress.cache.ttl.
- Lowering ndots does not break svc.namespace names: they are tried as absolute first, then via the search list, costing extra queries.
