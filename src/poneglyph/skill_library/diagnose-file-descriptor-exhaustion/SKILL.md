---
name: diagnose-file-descriptor-exhaustion
description: "use this when open, socket or accept fails with Too many open files. Distinguish EMFILE from ENFILE, inspect the running worker's RLIMIT_NOFILE, separate leaks from demand and size a systemd limit."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "file-descriptor-exhaustion, emfile, enfile, linux, systemd, resource-limits"
  example-task: "After several hours the API stops accepting connections. Find the leaking resource or justify a higher limit."
---

# Diagnose file descriptor exhaustion

## When to use

Collect the syscall, errno, worker PID, load and process start time. A connection timeout with free descriptors also needs queue and network diagnostics.

## Prerequisites

Use Linux procfs, lsof and permission to inspect the target process. For managed services identify the real worker in the unit's cgroup. The main PID may only supervise workers.

## Decision table

| Situation | Action |
| --- | --- |
| `EMFILE` on open or accept | Compare that process's descriptor table with its soft limit. |
| `ENFILE` on open | Compare allocated file handles with the host ceiling and inspect other processes. |
| Count rises with load then plateaus | Size pools, concurrency and headroom per worker. |
| Baseline climbs after each idle period | Group descriptor targets and trace the lifetime of the growing class. |

## Steps / commands

1. Select the affected `pid` in its PID namespace. Capture these values before any restart.

```sh
ps -p "$pid" -o pid,lstart,comm
grep 'Max open files' "/proc/$pid/limits"
sudo find "/proc/$pid/fd" -mindepth 1 -maxdepth 1 -printf '%f\n' | wc -l
sudo lsof -nP -p "$pid" | awk '$4 ~ /^[0-9]/ {print $5}' | sort | uniq -c
cat /proc/sys/fs/file-nr /proc/sys/fs/nr_open
```

2. Check for permission errors before trusting counts from a pipeline. Repeat at equal load and after the configured idle timeout. Check `ss -tanp` for a growing set of `CLOSE-WAIT` sockets owned by the worker. Inspect repeated file paths, pipes and `anon_inode` targets in procfs.
3. Exercise cancellation, retry and exception paths. Close bodies, files and sockets in guaranteed cleanup. Bound pool sizes and queued work. Re-run the cycle.
4. If demand is legitimate, total baseline + inbound sockets + outbound pool + open files + margin per process. For a measured budget below 8192, use `sudo systemctl edit "$unit"` to add this drop-in.

```ini
[Service]
LimitNOFILE=8192:8192
```

5. Before applying a higher limit, check dependencies for `select(2)`. Drain one instance, run `sudo systemctl daemon-reload` and `sudo systemctl restart "$unit"`, then inspect the new worker's limits. Roll out only after a load test.

## Pitfalls

- The soft limit is one above the highest allocatable FD number. Linux `select` cannot represent descriptors above 1023 in the usual userspace interface.
- Shell `ulimit` affects descendants. An existing service keeps its limits. Raw lsof line counts include memory maps, cwd and executables.

## Result format

Return errno, PID, soft/hard values, peak and post-idle counts by type. Require a stable baseline over repeated cycles and successful opens at peak load.

## Failure cases

- If `file-nr` approaches its third field, locate system-wide pressure. Its first field counts allocated file handles, which multiple FDs can share.
- If a hard-limit change fails, check `nr_open` and the parent runtime's ceiling. If procfs is restricted, obtain authorized host metrics before concluding the count is zero.

## Sources

- [Linux RLIMIT_NOFILE](https://man7.org/linux/man-pages/man2/getrlimit.2.html)
- [Linux open errors](https://man7.org/linux/man-pages/man2/open.2.html)
- [Descriptor entries](https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html)
- [File handles and nr_open](https://docs.kernel.org/admin-guide/sysctl/fs.html)
- [systemd execution limits](https://man7.org/linux/man-pages/man5/systemd.exec.5.html)
- [Linux select descriptor ceiling](https://man7.org/linux/man-pages/man2/select.2.html)
