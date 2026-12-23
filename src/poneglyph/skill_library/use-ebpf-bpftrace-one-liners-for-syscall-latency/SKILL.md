---
name: use-ebpf-bpftrace-one-liners-for-syscall-latency
description: "use this when diagnosing mysterious tail-latency spikes in production Linux services (slow disk `read`/`write`, DNS `connect`, or `futex` contention) with low-overhead kernel-side eBPF `bpftrace` histograms instead of heavy `strace` tracing. Not for kernels without BPF/BTF support."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "observability, ebpf, bpftrace, linux, performance"
  example-task: "Attach a 10-second `bpftrace` tracepoint histogram on `syscalls:sys_enter_read`/`sys_exit_read` for one PID to isolate slow I/O tail latency without pausing the process."
---
# Use eBPF bpftrace one-liners for syscall latency

## When to use / not
- Use on Linux >=5.x (with BTF enabled) when `strace` would slow a latency-sensitive production process by 10–50x and you need clean kernel-aggregated latency histograms.
- Never trace high-frequency events (`sched_switch`, `malloc`) with per-event `printf` to stdout in production (floods ring buffers)—aggregate in-kernel with `@hist = hist(...)` and always bound duration.

## Steps
1. **Verify kernel eBPF/BTF support and least-privilege access:** check `bpftrace --version` unprivileged first and verify `/sys/kernel/btf/vmlinux` exists; then list available tracepoints separately (`bpftrace -l 'tracepoint:syscalls:sys_enter_read'`) with root or `CAP_BPF` + `CAP_PERFMON` (prefer tracepoints over unstable kprobes).
2. **Discover stable tracepoint names first:** run `sudo bpftrace -l 'tracepoint:syscalls:sys_enter_*'` to confirm exact syscall tracepoint names on your kernel.
3. **Run a complete PID-scoped syscall latency one-liner with exit guard and auto-stop:** `bpftrace -e 'tracepoint:syscalls:sys_enter_read /pid == $1/ { @start[tid] = nsecs; } tracepoint:syscalls:sys_exit_read /@start[tid]/ { @us = hist((nsecs - @start[tid]) / 1000); delete(@start[tid]); } interval:s:10 { exit(); }' <PID>`.
4. **Cross-check with block-layer latency only as a secondary probe:** compare syscall exit latency against block-layer `biolatency` (`tracepoint:block:block_rq_issue`/`complete`) as a counter-check to separate page-cache hits from slow underlying storage.
5. **Detach cleanly and verify zero lingering overhead:** press `Ctrl-C` (or let `interval:s:10 { exit(); }` finish) so `bpftrace` unloads its eBPF programs automatically, and save the histogram output for postmortem evidence.

## Pitfalls
- Using `strace -f` on a busy production database or API server instead of eBPF—`strace` stops every thread twice per syscall via `ptrace`, severely degrading throughput.
- Forgetting `delete(@start[tid]);` inside `sys_exit_*` (or keying by `pid` instead of thread `tid`), leaking map entries or corrupting multi-threaded timings.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
