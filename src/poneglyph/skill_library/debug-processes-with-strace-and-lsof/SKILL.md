---
name: debug-processes-with-strace-and-lsof
description: "Use this when a Linux process hangs, is slow, fails with unclear errors, or leaks files and sockets. Covers strace for syscalls (-f, -e trace, -T timing, -p attach), lsof for open files and ports, /proc inspection, ss for sockets, perf and gdb basics, and container/ptrace permissions."
metadata:
  version: "1.0.1"
  tags: "strace, lsof, linux-debugging, proc, ss, syscalls, troubleshooting"
  example-task: "A service hangs on startup with no logs, and another hits 'too many open files' after days. Diagnose both on Linux."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Debug processes with strace and lsof

## Decision table

| Situation | Do |
| --- | --- |
| Hanging process | strace -f -p PID to see the blocking syscall (futex, connect, read) |
| Which file or config is read | strace -f -e trace=openat,stat -o trace.txt cmd |
| Too many open files | ls /proc/PID/fd \| wc -l, lsof -p PID, compare with cat /proc/PID/limits |
| What listens on a port | ss -ltnp 'sport = :8080' |

## Commands and code

```bash
strace -f -tt -T -e trace=network,openat -p $(pgrep -f myservice)
strace -c -f ./cmd    # syscall summary
lsof -p 1234 | awk '{print $5}' | sort | uniq -c | sort -rn | head
cat /proc/1234/limits | grep 'open files'
ss -tanp state established '( dport = :5432 )' | wc -l
```

## Pitfalls

- strace slows the target massively; avoid long traces on hot production processes (consider perf trace or bpftrace).
- Containers often block ptrace; use kubectl debug with --profile=sysadmin (one value) or run on the node.
- A blocked futex means waiting on a lock or condition; look at application thread dumps next.
- Deleted but open files still use disk space: lsof +L1.
