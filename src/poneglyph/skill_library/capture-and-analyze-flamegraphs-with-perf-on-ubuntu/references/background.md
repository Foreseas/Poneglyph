# Capture and analyze flamegraphs with perf on Ubuntu: background

## Notes
On modern Ubuntu 24.04+, system packages are compiled with frame pointers enabled by default, making `-g` (`fp`) unwinding fast and low-overhead.

## Result format
Bounded 30s `perf.data` capture, rendered interactive `cpu.svg`, and top 3 wide-plateau hot functions with caller paths and sample-share percentages.

## Failure cases
- `perf` fails inside a container with `Permission denied`—containers block `perf_event_open` via capabilities and security profiles (seccomp, AppArmor, SELinux); profile from the host namespace (`perf record -p <host_pid>`) or verify both `CAP_PERFMON` and the container security profile.
- `perf.data` grows huge under `--call-graph dwarf`—lower frequency (`-F 49`), shorten duration (`sleep 10`), or switch to frame-pointer builds (`-g`).
- Process is idle (0% CPU) while latency is high—switch to off-CPU profiling (`perf sched` or `bpftrace` offcputime) because on-CPU flame graphs only see running threads.

## Sources (checked 2026-12-23)
- Brendan Gregg CPU Flame Graphs Guide and Scripts: https://www.brendangregg.com/FlameGraphs/cpuflamegraphs.html
- Linux Kernel `perf-record(1)` Man Page: https://man7.org/linux/man-pages/man1/perf-record.1.html
- Ubuntu Performance Profiling with Frame Pointers Documentation: https://ubuntu.com/blog/ubuntu-performance-engineering-with-frame-pointers-by-default
