# Diagnose Linux OOM killer events and cgroup memory limits: background

## Notes
On cgroup v2 systems, setting `MemoryHigh=` slightly below `MemoryMax=` in systemd gives the kernel and operators early pressure signals before a hard `SIGKILL`.

## Result format
Confirmed OOM type (host vs. cgroup), victim process RSS/cgroup peak numbers, and a concrete limit or concurrency remediation.

## Failure cases
- Zero OOM entries in `dmesg` or `memory.events` despite exit code 137—treat the cause as still unresolved until you check kernel log rotation, recreated/ephemeral cgroups, `systemd-oomd` logs, and orchestrator events (liveness probes, eviction, or external `kill -9`).
- Memory usage climbs due to `/dev/shm` or tmpfs files—check `shmem` in `memory.stat` and `df -h /dev/shm`; tmpfs counts against cgroup RAM.
- Containerd/Kubernetes hides `/sys/fs/cgroup` paths—inspect `kubectl describe pod` (`Reason: OOMKilled`) and node `journalctl -k`.

## Sources (checked 2026-12-23)
- Linux Kernel Documentation Control Group v2 Memory Interface: https://docs.kernel.org/admin-guide/cgroup-v2.html
- Linux Kernel Documentation Memory Pressure Stall Information (PSI): https://docs.kernel.org/accounting/psi.html
- systemd.resource-control(5) MemoryHigh and MemoryMax Manual: https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html
