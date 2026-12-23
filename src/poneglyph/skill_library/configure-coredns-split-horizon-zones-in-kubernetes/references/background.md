# Configure CoreDNS split-horizon zones in Kubernetes: background

## Notes
On managed Kubernetes (EKS/GKE/AKS), check whether your cloud add-on overwrites the `coredns` ConfigMap—configure custom Corefile blocks through the managed add-on configuration or `NodeLocal DNSCache`.

## Result format
Verified split-horizon CoreDNS routing resolving private corporate zones via internal DNS while preserving fast cluster and public DNS.

## Failure cases
- CoreDNS pods enter `CrashLoopBackOff` with `Loop detected`: upstream resolver is bouncing queries back to CoreDNS—fix the upstream forwarder or point to a non-looping VPC resolver IP.
- Private domain queries return `SERVFAIL` or timeout: check VPC security groups/firewalls for UDP+TCP 53 from cluster node/pod CIDRs to the private DNS servers.

## Sources (checked 2026-12-23)
- Kubernetes Official Documentation: Customizing DNS Service (CoreDNS ConfigMap) (https://kubernetes.io/docs/tasks/administer-cluster/dns-custom-nameservers/)
- CoreDNS Official Manual: forward Plugin Specification (https://coredns.io/plugins/forward/)
- CoreDNS Manual: Corefile Syntax & Plugins (https://coredns.io/manual/plugins/)
