# Use eBPF bpftrace one-liners for syscall latency: background

## Notes
Keying `@start[tid]` by thread ID (`tid`, not process `pid`) is essential for multi-threaded services so concurrent threads never overwrite each other's timestamps.

## Result format
A bounded, low-overhead kernel-side microsecond latency histogram isolating slow syscalls for a target PID.

## Failure cases
- `bpftrace` fails with missing kernel headers: ensure kernel BTF (`/sys/kernel/btf/vmlinux`) is available or install matching `linux-headers-$(uname -r)`.
- Histogram shows mostly zero/garbage durations: `sys_exit_*` fired for a syscall that started before `bpftrace` attached—guard with `/@start[tid]/` filter on the exit probe.

## Sources (checked 2026-12-23)
- bpftrace Official One-Liner Tutorial: https://bpftrace.org/tutorial-one-liners
- bpftrace Official Reference Guide: https://github.com/bpftrace/bpftrace/blob/master/man/adoc/bpftrace.adoc
- Linux Kernel Official Documentation: BPF and Tracepoints (https://docs.kernel.org/bpf/index.html)
