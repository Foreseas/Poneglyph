# Inspect network sockets and ports with ss: background

## Notes
Persistently growing `CLOSE_WAIT` counts are a strong clue to investigate unclosed HTTP/DB sockets, stuck handlers or half-closed connections in the owning process.

## Result format
Exact ss filter command used, listening PID/bind-address (127.0.0.1 vs 0.0.0.0 vs ::), state summary and next action.

## Failure cases
- Process listens on 127.0.0.1:8080 instead of 0.0.0.0:8080 so container/LAN clients get connection refused: update bind host explicitly (with proper firewalling).
- ss missing inside minimal distroless container: inspect from host network namespace or via nsenter/procfs (/proc/net/tcp) if permitted.

## Sources (checked 2026-12-22)
- ss(8) Linux manual page, iproute2 (man7.org/linux/man-pages/man8/ss.8.html)
- Brendan Gregg Linux network troubleshooting checklist (brendangregg.com)
