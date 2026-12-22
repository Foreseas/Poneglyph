---
name: inspect-network-sockets-and-ports-with-ss
description: "use this when checking which process is listening on a port, diagnosing \"address already in use\", counting TIME_WAIT/CLOSE_WAIT leaks or inspecting active TCP/UDP connections on Linux using ss (iproute2). Not for packet-payload inspection (use tcpdump/wireshark)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, linux, networking, debugging, sysadmin"
  example-task: "Find which PID is holding port 8080 open and summarize TCP socket states on a Linux server using ss."
---
# Inspect network sockets and ports with ss

## When to use / not
- Use on Linux hosts and containers for fast socket inspection (replaces deprecated netstat).
- Not for decrypting TLS traffic, packet captures or configuring firewall rules.

## Steps
1. List listening TCP/UDP ports with numeric ports and process names: `ss -tulnp` (`-n` disables service-name lookup; `-r` requests hostname/service resolution; showing PIDs/process names for other users' processes requires root or appropriate `/proc` access like `CAP_SYS_PTRACE`/`CAP_DAC_READ_SEARCH`, not just `CAP_NET_ADMIN`).
2. Filter directly by port instead of piping giant output: ss -ltnp 'sport = :8080' or active connections to a remote host: ss -tnp 'dst 10.0.0.5 and dport = :443'.
3. Summarize socket counts cleanly with ss -s to spot exhaustion (thousands of TIME_WAIT or CLOSE_WAIT connections immediately stand out).
4. Show socket memory buffers, congestion control and RTT metrics with ss -tinp on suspect slow connections (Recv-Q / Send-Q buildup signals stalled readers or network congestion).
5. Check Unix domain sockets with ss -xlnp when debugging local Docker, Postgres, systemd or proxy socket mismatches.

## Pitfalls
- Running `ss -r` on broken DNS hosts: hangs trying reverse lookups (default `ss` resolves `/etc/services` names; `-n` disables service lookup).
- Confusing `TIME_WAIT` (normal kernel cooldown after active close) with `CLOSE_WAIT` (a clue that the local process has not yet closed its socket—investigate slow handlers, half-closed protocols or connection leaks before assuming a leak).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
