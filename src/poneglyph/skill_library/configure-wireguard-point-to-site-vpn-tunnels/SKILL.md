---
name: configure-wireguard-point-to-site-vpn-tunnels
description: "use this when setting up a secure, minimal WireGuard UDP VPN tunnel between a client/remote host and a private Linux gateway using `wg-quick`, strict `AllowedIPs`, and proper MTU/NAT rules. Not for multi-region BGP enterprise SD-WAN meshes."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, wireguard, vpn, networking, linux"
  example-task: "Configure a Linux WireGuard gateway (`wg0`) with split-tunnel `AllowedIPs`, NAT forwarding, and NAT-traversal keepalive."
---
# Configure WireGuard point-to-site VPN tunnels

## When to use / not
- Connecting remote laptops or branch servers securely to a private VPC/home subnet over an encrypted WireGuard tunnel.
- Large dynamic mesh networks requiring automated SSO key distribution (consider Tailscale/Headscale or Nebula on top of WireGuard).

## Steps
1. Generate Curve25519 keypairs on EACH host with restrictive permissions (`umask 077 && wg genkey | tee private.key | wg pubkey > public.key`) and optionally a shared `wg genpsk` preshared key for post-quantum defense-in-depth—never transmit private keys.
2. Assign a non-overlapping private tunnel subnet (e.g., `10.99.0.1/24` on the gateway, `10.99.0.2/32` on the peer) that does NOT collide with home/hotel Wi-Fi ranges like `192.168.1.0/24`.
3. Create `/etc/wireguard/wg0.conf` (`chmod 600`): set `[Interface]` `Address`, `ListenPort = 51820`, `PrivateKey`, and explicit `MTU = 1420` (or `1280`–`1380` over PPPoE/cellular links); in each `[Peer]` block set the peer's `PublicKey` (plus `Endpoint = <gateway-host>:51820` on the client).
4. Configure `[Peer]` `AllowedIPs` carefully: on the gateway, list only that peer's `/32` (or `/128`) tunnel IP; on the client, use split-tunnel subnets (e.g., `10.99.0.0/24, 10.20.0.0/16`) or `0.0.0.0/0` for IPv4 full-tunnel (add `::/0` ONLY if IPv6 addressing, forwarding, and firewall rules are configured on the gateway), plus `PersistentKeepalive = 25` on NATed clients.
5. Before starting, verify your LAN return route (static route or NAT masquerade), enable `net.ipv4.ip_forward=1` (and `net.ipv6.conf.all.forwarding=1` if routing IPv6) in `/etc/sysctl.d/99-wireguard.conf`, open UDP `51820`, and add scoped `nftables` forward/NAT rules for `wg0`.
6. Start and enable with `sudo systemctl enable --now wg-quick@wg0`, send test traffic (e.g., `ping 10.99.0.1`) to initiate a handshake, then verify `sudo wg show` reports a fresh `latest handshake` and non-zero `transfer` counters on both ends.

## Pitfalls
- Using `0.0.0.0/0` in `AllowedIPs` on a remote server peer without policy routing—this immediately hijacks the server's default route and locks you out of SSH.
- Leaving `MTU` at 1500 or 1420 over a PPPoE/4G link (MTU 1492/1400), causing TLS handshakes and SSH sessions to hang after connecting.
- Forgetting `PersistentKeepalive = 25` on a client behind stateful NAT when the gateway needs to initiate connections back to the client.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
