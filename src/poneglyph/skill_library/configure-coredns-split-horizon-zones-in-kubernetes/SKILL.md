---
name: configure-coredns-split-horizon-zones-in-kubernetes
description: "use this when Kubernetes pods must resolve private corporate domains (e.g., `corp.internal`) via on-prem/VPC DNS servers while sending public internet domains to upstream resolvers, using CoreDNS conditional forwarding blocks in the `coredns` ConfigMap. Not for editing `/etc/resolv.conf` inside individual containers."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, kubernetes, coredns, dns, networking"
  example-task: "Add a dedicated `corp.internal:53` Corefile server block with `forward . 10.20.0.53 10.20.0.54` and `cache 30` in `kube-system/coredns`."
---
# Configure CoreDNS split-horizon zones in Kubernetes

## When to use / not
- Use when cluster workloads need split-horizon private DNS resolution for internal corporate zones, VPN/DirectConnect services, or private cloud endpoints.
- Never hardcode private IPs in pod `hostAliases` for dynamic internal services, and never remove the default `loop` plugin (prevents catastrophic DNS forwarding loops).

## Steps
1. **Inspect the live CoreDNS ConfigMap and back it up first:** run `kubectl -n kube-system get configmap coredns -o yaml > coredns-backup.yaml` before making any edits.
2. **Add a dedicated multi-line zone server block in the `Corefile`:** append a separate block (one directive per line, no semicolons) for the private zone rather than rewriting the cluster root `.` block—e.g. `corp.internal:53` containing `errors`, `cache 30`, and `forward . 10.20.0.53 10.20.0.54 { prefer_udp }` on separate lines.
3. **Keep `loop` and `ready` intact and avoid forwarding loops:** ensure the upstream private DNS servers do NOT forward `corp.internal` back to the Kubernetes cluster DNS, and retain `reload` so CoreDNS picks up ConfigMap updates automatically (~30–60 s) without pod restarts.
4. **Tune `ndots` or use trailing dots if internal lookups trigger excessive search-path queries:** remember Kubernetes pods default to `ndots: 5`, so `db.corp.internal` gets expanded across cluster search domains first unless pods query `db.corp.internal.` or lower `ndots`.
5. **Verify resolution and CoreDNS health/metrics from a debug pod:** watch `kubectl -n kube-system logs -l k8s-app=kube-dns --tail=50` for reload errors, then run `dig +short api.corp.internal` and `dig +short example.com` from a test pod to confirm split-horizon routing.

## Pitfalls
- Syntax typo in the `Corefile` breaking cluster-wide `cluster.local` DNS—keep a backup YAML and test the candidate Corefile in an isolated non-production pod/instance (note: `coredns -conf` starts the server rather than dry-run linting), verifying internal, public, and `cluster.local` lookups before rollout.
- Forgetting network policies or VPC firewall rules allowing CoreDNS pod IPs to reach the private DNS servers on UDP/TCP port 53.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
