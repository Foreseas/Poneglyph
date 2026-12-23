---
name: trace-system-calls-and-file-access-with-strace
description: "use this when debugging why a Linux binary fails to open config files, hangs on network/IPC calls, or hits unexpected permission errors by tracing filtered syscalls with `strace`. Not for continuous production profiling (use eBPF/perf instead)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, linux, strace, debugging, syscalls"
  example-task: "Use filtered `strace -f -e trace=file` to discover which missing config path or EACCES permission causes a daemon to fail on startup."
---
# Trace system calls and file access with strace

## When to use / not
- A program exits with an unhelpful error ('file not found', 'permission denied'), hangs silently, or ignores a config file and you need exact OS-level facts.
- High-throughput latency-sensitive production processes (ptrace pauses the target twice per syscall and can slow it 10x–50x; use `bpftrace`/`perf` instead).

## Steps
1. Narrow the trace scope BEFORE running `strace` so output stays readable and overhead stays low: use `-e trace=file` (path lookups/opens), `-e trace=network` (sockets/connects), `-e trace=process` (exec/fork), or `-e trace=%desc`.
2. Follow child threads and forked workers with `-f`, include microsecond timestamps (`-tt`) and syscall durations (`-T`), and expand string arguments (`-s 256`) so file paths and error strings are not truncated.
3. Write logs to a private file (`mktemp` or mode 0600, not a predictable `/tmp/trace.log`) and filter attaches tightly: `strace -f -tt -T -s 256 -e trace=%file,%network -o "$LOG" ./my-app` or `strace -f -e trace=%file,%network -p <PID> -tt -T`.
4. Use `-Z` (`strace -f -Z -e trace=%file,%network ./my-app`) to spot `ENOENT`, `EACCES`, `ECONNREFUSED`, or `ETIMEDOUT`, then re-check WITHOUT `-Z` to distinguish harmless dynamic-loader search-path fallback `ENOENT`s (where a later path succeeds) from fatal missing libraries or configs.
5. For quick bottleneck summaries across a run, use `-c` (`strace -f -c ./my-app`) to print a sorted table of syscall counts, errors, and total time.
6. Clean up `/tmp/trace.log` promptly—`read`/`write` traces can contain secrets, tokens, or PII if unfiltered.

## Pitfalls
- Attaching unfiltered `strace -f` to a busy production database or web server, causing severe latency spikes or freezes.
- Forgetting `-f` on multi-threaded Go/JVM/Node programs, seeing only the idle main thread waiting on `futex`.
- Pasting raw `strace` output containing `read()`/`write()` buffers (which may include passwords or session cookies) into public bug tickets.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
