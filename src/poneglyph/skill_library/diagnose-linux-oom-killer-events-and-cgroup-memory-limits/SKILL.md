---
name: diagnose-linux-oom-killer-events-and-cgroup-memory-limits
description: "use this when a Linux daemon or container exits suddenly with SIGKILL (exit code 137) and you need to confirm whether the kernel OOM killer or a cgroup v2 memory limit terminated it and pinpoint the root cause. Not for application-level heap profiling."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, linux, oom-killer, cgroups, troubleshooting"
  example-task: "Inspect dmesg, journalctl, and cgroup v2 memory.events after a worker container dies with exit code 137."
---
# Diagnose Linux OOM killer events and cgroup memory limits

## When to use / not
- A process or container dies unexpectedly with exit code 137 (`Killed`) and you need to distinguish host OOM, cgroup memory-limit OOM, and external `kill -9`.
- Profiling language-specific object allocations inside an already-identified leaking app.

## Steps
1. Check kernel logs immediately for OOM records: run `dmesg -T | grep -iE 'oom|killed process|memory cgroup'` or `journalctl -k --since '2 hours ago' | grep -iE 'oom-kill|killed process'`.
2. Read the OOM summary line carefully: note whether it says `Memory cgroup out of memory` (container/systemd slice hit its limit) versus `Out of memory: Killed process` (whole-host memory exhaustion), plus the victim PID, `anon-rss`, `file-rss`, and `oom_score_adj`.
3. Inspect cgroup v2 counters for the affected unit or container (`/sys/fs/cgroup/<slice>/memory.max`, `memory.peak`, `memory.events` fields `oom` and `oom_kill`, and `memory.stat` for `anon` vs `file` vs `slab`).
4. Check historical time-series metrics of PSI (Pressure Stall Information, e.g., scraped from `/proc/pressure/memory` or `<cgroup>/memory.pressure`) to see whether sustained memory thrashing preceded the kill—live PSI files alone only reflect current pressure after the event.
5. Compare `memory.high` (soft throttle) and `memory.max` (hard kill) against actual steady-state RSS plus peak burst—remember runtime memory ceilings (e.g., `GOMEMLIMIT`, JVM `-XX:MaxRAMPercentage`, Node `--max-old-space-size`) should sit ~15–25% below `memory.max`.
6. Apply targeted fixes: raise the cgroup limit if workload legitimately grew, bound worker concurrency/cache size, or set `oom_score_adj` carefully only for critical system daemons rather than disabling OOM killer globally.

## Pitfalls
- Assuming exit code 137 always means host RAM was full—a tight cgroup `memory.max` kills the process even when the host has 80% free RAM.
- Misreading Linux page cache (`file` memory) as leaked memory—kernel reclaims clean page cache before OOM, whereas `anon` and dirty/shmem/tmpfs memory cannot be dropped.
- Setting `vm.overcommit_memory=2` blindly on a running host without sizing swap/commit ratios, breaking `fork()` calls.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
