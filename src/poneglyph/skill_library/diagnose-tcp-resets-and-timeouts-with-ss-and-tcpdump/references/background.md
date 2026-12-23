# Diagnose TCP resets and timeouts with ss and tcpdump: background

## Notes
`ss -ltn` shows `Recv-Q` (current completed SYN queue waiting for `accept()`) vs `Send-Q` (effective listen backlog limit) for listening sockets.

## Result format
Pinpointed root cause of TCP timeouts or resets backed by bounded `ss` metrics and control-flag `tcpdump` evidence.

## Failure cases
- `tcpdump` shows outbound `SYN` packets leaving the NIC with zero reply: verify routing (`ip route get <IP>`), security groups/nftables on both ends, and MTU blackholes (PMTUD).
- Server `Recv-Q` equals `Send-Q` on listening socket: app workers cannot `accept()` fast enough—check thread/event-loop stalls and `net.core.somaxconn`.

## Sources (checked 2026-12-23)
- Linux man-pages: ss(8) — Utility to Investigate Sockets (https://man7.org/linux/man-pages/man8/ss.8.html)
- tcpdump Official Documentation: tcpdump(1) (https://www.tcpdump.org/manpages/tcpdump.1.html) & pcap-filter(7) (https://www.tcpdump.org/manpages/pcap-filter.7.html)
