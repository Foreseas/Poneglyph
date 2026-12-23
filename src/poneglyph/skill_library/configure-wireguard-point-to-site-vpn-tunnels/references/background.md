# Configure WireGuard point-to-site VPN tunnels: background

## Notes
WireGuard is cryptographically silent: it does not reply to unauthenticated packets, so port scanners see UDP 51820 as open|filtered and misconfigured keys simply show no handshake.

## Result format
Active `wg0` service with `chmod 600` configs, verified `wg show` handshake, and confirmed ping/TCP reachability across the tunnel.

## Failure cases
- No `latest handshake` in `wg show`—verify UDP 51820 is open in cloud security groups and host firewall, and double-check that public keys were not swapped.
- Handshake succeeds and ping works, but HTTPS/SSH hangs—lower `MTU` on `wg0` (e.g., `MTU = 1360`) and check TCP MSS clamping on the gateway.
- Client reaches gateway `10.99.0.1` but not LAN hosts—confirm `net.ipv4.ip_forward=1`, firewall forward-chain allow rule, and that LAN hosts have a return route via the gateway (or NAT masquerade is configured before bring-up).

## Sources (checked 2026-12-23)
- WireGuard Official Quick Start Documentation: https://www.wireguard.com/quickstart/
- wg-quick(8) Linux Manual Page: https://man7.org/linux/man-pages/man8/wg-quick.8.html
- WireGuard Formal Protocol and Cryptokey Routing Paper: https://www.wireguard.com/papers/wireguard.pdf
