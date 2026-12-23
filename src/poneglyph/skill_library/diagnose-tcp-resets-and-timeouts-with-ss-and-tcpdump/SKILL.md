---
name: diagnose-tcp-resets-and-timeouts-with-ss-and-tcpdump
description: "use this when a Linux service suffers intermittent `Connection reset by peer` (RST), hung SYN handshakes, or silent idle timeouts and you need bounded `ss` socket inspection and targeted `tcpdump` packet captures to pinpoint whether client, firewall/LB, or server dropped the flow. Not for deep TLS application payload decryption."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, networking, linux, tcp, debugging"
  example-task: "Capture TCP SYN/FIN/RST flags on port 443 to prove a stateful NAT firewall dropped an idle connection after 300 seconds before the server responded."
---
# Diagnose TCP resets and timeouts with ss and tcpdump

## When to use / not
- Use when application logs show opaque socket errors (`ECONNRESET`, `ETIMEDOUT`, `EOF`) and you need wire-level proof of who sent RST or where SYN retransmits stalled.
- Never run unfiltered `tcpdump` without `-c` packet limits or BPF host/port filters on busy production nodes (can spike CPU and fill disks); never capture or share sensitive unencrypted payloads/credentials.

## Steps
1. **Inspect live socket states, queues, and retransmits first with `ss`:** run `ss -tinp 'dport = :443 or sport = :443'` to view Send-Q/Recv-Q backlogs, `cwnd`, `rtt`, and `retrans` counts without packet-capture overhead, and check `nstat -az TcpExt*` for `ListenOverflows` or `TCPTimeouts`.
2. **Build a narrow BPF filter with bounded packet/time limits in a private directory:** combine host, TCP port, and control flags (e.g., `sudo timeout 60 tcpdump -nn -i any -s 96 -c 500 'host <IP> and tcp port <PORT> and (tcp[tcpflags] & (tcp-syn|tcp-fin|tcp-rst) != 0)' -w "$PCAP_DIR/diag.pcap"`)—note that `-s 96` can still capture early payload bytes, so restrict file permissions and purge captures after analysis.
3. **Distinguish SYN timeout vs immediate RST vs mid-stream RST:** repeated `SYN` with zero `SYN-ACK` points to firewall drop, routing blackhole, or full listen queue; immediate `SYN -> RST` means nothing is listening on that port (or active reject rule); mid-stream `RST` after an idle gap points to a stateful NAT/LB idle timeout or crashed backend process.
4. **Check TTL and sequence numbers as a clue (not sole proof) of WHO sent the RST:** compare the IP `ttl` and TCP sequence numbers of the `RST` against normal server packets—a mismatched TTL can hint at a middlebox/firewall, which you should corroborate against peer and load-balancer logs.
5. **Clean up capture files and correlate timestamps with server logs:** delete temporary `.pcap` files once analyzed (`rm -f /tmp/diag.pcap`) and match exact microsecond timestamps against LB/app logs to fix idle timeouts, keepalives, or listen backlog (`somaxconn`).

## Pitfalls
- Omitting `-nn` in `tcpdump`, which triggers slow reverse-DNS lookups on every packet and lags live output.
- Capturing full payloads (`-s 0`) onto root disk without `-c` or `-W/-C` rotation limits, filling `/` on a production server.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
