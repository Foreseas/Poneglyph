---
name: use-linux-cgroups-v2-to-cap-service-cpu-and-ram
description: "use this when a noisy background worker, build job, or daemon on a shared Linux host threatens to starve other services and you want hard/soft CPU and memory ceilings via cgroups v2 (`systemd-run` or unit drop-ins) with PSI pressure monitoring. Not for legacy cgroups v1 hybrid hierarchies."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, linux, cgroups, systemd, resource-limits"
  example-task: "Cap a nightly indexing service to 150 % CPU, 1.5 GiB soft RAM (`MemoryHigh`), and 2 GiB hard RAM (`MemoryMax`) via a systemd `[Service]` drop-in and verify `cpu.max`, `memory.high`, and `memory.max` under its ControlGroup path."
---
# Use Linux cgroups v2 to cap service CPU and RAM

## When to use / not
- Use on modern Linux kernels (>=5.x, unified cgroups v2 hierarchy) to isolate runaway services, cron jobs, or batch workers cleanly.
- Not on legacy cgroups v1 systems (check `stat -fc %T /sys/fs/cgroup` returns `cgroup2fs` first) or without setting `MemoryHigh` below `MemoryMax` when you want graceful throttling before OOM kills.

## Steps
1. **Verify unified cgroups v2 is active:** run `stat -fc %T /sys/fs/cgroup` and confirm output is `cgroup2fs`.
2. **Apply CPU and memory caps declaratively via a systemd `[Service]` drop-in:** run `systemctl edit myworker.service`, add a `[Service]` section with `CPUQuota=150%`, `MemoryHigh=1536M`, `MemoryMax=2G` (and optionally `MemorySwapMax=0` if swap thrashing is worse than an earlier OOM kill), then reload/apply (`systemctl daemon-reload && systemctl restart myworker.service`) and verify `cpu.max`, `memory.high`, and `memory.max` under `/sys/fs/cgroup$(systemctl show -p ControlGroup --value myworker.service)` (`cgroup.stat` does NOT display limits).
3. **Use `systemd-run --scope` for ad-hoc heavy CLI jobs:** wrap one-off runs with `systemd-run --user --scope -p CPUQuota=100% -p MemoryMax=1G -- ./heavy-job.sh` (optionally adding `MemorySwapMax=0`, noting it raises OOM risk under bursts).
4. **Inspect live usage and Pressure Stall Information (PSI):** check `systemctl status myworker.service`, `systemd-cgtop`, and read `/sys/fs/cgroup/.../memory.events` (`high`, `max`, `oom_kill`) and `cpu.pressure` / `memory.pressure` to spot throttling before users notice.
5. **Tune `MemoryHigh` and `CPUWeight` iteratively from observed telemetry:** if `memory.events` shows frequent `oom_kill`, fix the app leak or raise `MemoryMax` with a 15–25 % buffer above `MemoryHigh`.

## Pitfalls
- Leaving `MemorySwapMax` unset on a swap-enabled host when swap latency is unacceptable (it can spill into disk swap)—conversely, setting `MemorySwapMax=0` increases immediate OOM-kill risk if `MemoryMax` is tight.
- Writing manually to `/sys/fs/cgroup/` for systemd-managed services, which systemd overwrites on reload/restart.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
