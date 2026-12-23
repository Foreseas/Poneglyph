# Use Linux cgroups v2 to cap service CPU and RAM: background

## Notes
In cgroups v2, `MemoryHigh` applies backpressure and page reclaim smoothly, giving latency-sensitive monitoring a warning window before `MemoryMax` triggers an immediate OOM kill.

## Result format
Enforced, systemd-managed cgroups v2 CPU and memory ceilings verified against `memory.events` and PSI metrics.

## Failure cases
- `systemd-run --user` fails with missing memory controller delegation: ensure user slice has `Delegate=cpu cpuset io memory pids` enabled in `/etc/systemd/system/user@.service.d/delegate.conf`.
- Service gets OOM-killed repeatedly right at startup: measure total cgroup memory peak (anon + page cache + kernel memory, not just process RSS) with `MemoryAccounting=yes` (`MemoryPeak`) before locking `MemoryMax`.

## Sources (checked 2026-12-23)
- Linux Kernel Official Documentation: Control Group v2 (cgroups-v2) (https://docs.kernel.org/admin-guide/cgroup-v2.html)
- systemd Official Manual: systemd.resource-control(5) (https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html)
