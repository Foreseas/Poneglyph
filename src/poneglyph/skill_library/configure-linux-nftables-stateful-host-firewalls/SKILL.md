---
name: configure-linux-nftables-stateful-host-firewalls
description: "use this when writing an atomic, dual-stack (`inet`) stateful host firewall in `/etc/nftables.conf` on modern Linux distributions with default-drop inbound policy, safe SSH allowlisting, and rollback protection. Not for legacy `iptables` NAT scripts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, linux, nftables, firewall, networking"
  example-task: "Write a clean dual-stack `/etc/nftables.conf` with default-drop input, stateful established/related, ICMPv6 essentials, and SSH access."
---
# Configure Linux nftables stateful host firewalls

## When to use / not
- Securing Linux servers (Debian/Ubuntu/RHEL/Arch) using the native kernel `nftables` framework instead of deprecated `iptables`.
- Complex Kubernetes CNI/Cilium network policies or multi-interface enterprise BGP routers.

## Steps
1. Define a single `table inet filter` (covers both IPv4 and IPv6 atomically) inside `/etc/nftables.conf` and scope reloads strictly to your own table (`table inet filter; flush table inet filter;`) rather than `flush ruleset`, which wipes tables owned by Docker, fail2ban, or libvirt.
2. In the `input` chain (`type filter hook input priority filter; policy drop;`), ALWAYS allow three essentials first: loopback (`iifname "lo" accept`), stateful return traffic (`ct state established,related accept`), and drop invalid packets (`ct state invalid drop`).
3. Allow required ICMP and ICMPv6 explicitly (`ip protocol icmp accept` rate-limited; `ip6 nexthdr icmpv6 icmpv6 type { destination-unreachable, packet-too-big, time-exceeded, parameter-problem, nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert, echo-request } accept`)—blocking ICMPv6 Neighbor Discovery breaks IPv6 completely!
4. Allow only explicitly needed inbound ports (e.g., `tcp dport { 22, 80, 443 } accept`, restricting SSH `22` to management CIDRs or VPN interface `iifname "wg0"` where possible).
5. Back up the verified working ruleset first (`sudo nft list ruleset > /root/nftables-backup.conf`), validate syntax (`sudo nft -c -f /etc/nftables.conf`), and on remote servers schedule a timed rollback that RESTORES that prior backup (`sudo systemd-run --unit=nft-rollback --on-active=120 /usr/sbin/nft -f /root/nftables-backup.conf`—never `flush ruleset`), stopping the timer ONLY after a fresh second SSH login succeeds.
6. Enable persistence (`sudo systemctl enable --now nftables`) and verify active counters with `sudo nft list ruleset`.

## Pitfalls
- Dropping all `icmpv6` packets—IPv6 relies on ICMPv6 Neighbor Discovery (`nd-*`) and Path MTU Discovery (`packet-too-big`) to function at all.
- Running `nft flush ruleset` as a reload or rollback command, which strips every table on the host (leaving Docker, fail2ban, and host ports completely unfiltered)—always flush only your own table and roll back by restoring a verified backup file.
- Testing a default-drop ruleset over SSH without a timed rollback timer.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
