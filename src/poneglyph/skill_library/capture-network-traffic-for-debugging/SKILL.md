---
name: capture-network-traffic-for-debugging
description: "use this when a connection times out, resets or fails DNS lookup. Use tcpdump capture filters, flags, timing and resolver replies to locate the failure at an authorized endpoint."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "packet-capture, tcpdump, pcap, tcp, dns"
  example-task: "Capture one failing HTTPS request and tell me whether DNS, TCP setup or a reset caused it."
---

# Capture network traffic for debugging

## When to use

Scope a single authorized reproduction to the known peer, resolver, port and time window. Use application traces for encrypted request bodies or failures inside an established session.

## Prerequisites

Use Linux iproute2, tcpdump with libpcap, GNU timeout and capture permission in the workload network namespace. Set `peer` and `resolver` to numeric addresses. Protect captures as sensitive data.

## Decision table

| Situation | Action |
| --- | --- |
| No connection attempt visible | Check cached DNS, connection reuse, IPv6, a proxy or a different namespace. |
| Repeated SYNs without reply | Compare both endpoints before attributing a drop to a hop. |
| SYN then RST,ACK | A rejection appeared on this path. Check listener and intermediary logs. |
| DNS response has TC set | Look for a retry over TCP to the resolver. RCODE 3 means name error (NXDOMAIN), 2 means server failure (SERVFAIL). Silence proves neither. |

## Steps / commands

1. Run `ip route get "$peer"`, `ip route get "$resolver"` and `sudo tcpdump -D`. Include loopback for a local DNS stub. Linux `any` spans interfaces only in the current network namespace.
2. Check the filter without capturing. Start a bounded recording in a private directory. Redirect binary output as the calling user. Reproduce once from another terminal.

```sh
filter="(host $peer and tcp port 443) or (host $resolver and (udp port 53 or tcp port 53))"
sudo tcpdump -i any -d "$filter"
umask 077
dir=$(mktemp -d) || exit 1
sudo timeout -s INT 30s tcpdump -i any -nn -s 256 -c 200 -U -w - "$filter" > "$dir/trace.pcap"
```

3. Inspect stderr for dropped packets. GNU timeout normally returns 124 on expiry. Decode locally with `tcpdump -nn -tttt -r "$dir/trace.pcap"`. Use `-ttt` instead for inter-packet deltas. Keep the raw file restricted and expire it under the capture policy.
4. Match DNS transaction ID, name, type and response code. Correlate returned addresses with the actual connection. Follow both directions of the same address/port tuple through `[S]`, `[S.]`, `[.]`, then any reset `[R]` or `[R.]`.

## Pitfalls

- `-nn` suppresses name and service lookups. A 256-byte snapshot can still expose payload and can truncate DNS answers. Increase it only for the narrow authorized flow.
- Port 53 misses encrypted DNS. UDP 443 can be QUIC. Transmit checksum offload can make valid outgoing packets look corrupt on the sender.

## Result format

Return a redacted time-ordered packet summary, capture point, filter, drop count and first missing or negative response. State what the observed direction proves. A reset source address alone cannot identify its generator.

## Failure cases

- On drops, narrow the filter, reduce capture load or raise the capture buffer with `-B 4096` (KiB). Repeat before claiming packet loss.
- On an empty trace verify routing and fresh connections. Capture at the second endpoint with clocks aligned and account for address translation.

## Sources

- [tcpdump options and TCP output](https://man7.org/linux/man-pages/man1/tcpdump.1.html)
- [Capture filter syntax](https://man7.org/linux/man-pages/man7/pcap-filter.7.html)
- [TCP states and resets, RFC 9293](https://www.rfc-editor.org/rfc/rfc9293.html)
- [DNS over TCP, RFC 7766](https://www.rfc-editor.org/rfc/rfc7766.html)
- [GNU timeout status](https://man7.org/linux/man-pages/man1/timeout.1.html)
- [DNS header and response codes, RFC 1035](https://www.rfc-editor.org/rfc/rfc1035.html#section-4.1.1)
