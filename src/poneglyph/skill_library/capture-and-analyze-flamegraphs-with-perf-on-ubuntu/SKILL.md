---
name: capture-and-analyze-flamegraphs-with-perf-on-ubuntu
description: "use this when sampling Linux CPU stacks with `perf record` and rendering interactive SVG CPU flame graphs to pinpoint hot functions in compiled or JIT processes. Not for heap memory leak tracing."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "performance, linux, profiling, flamegraphs, perf"
  example-task: "Sample a busy C++/Go daemon for 30 seconds at 99 Hz with `perf record -g` and render a flame graph SVG."
---
# Capture and analyze flamegraphs with perf on Ubuntu

## When to use / not
- A Linux process is burning high CPU and you need exact stack-level attribution of where cycles are spent.
- The bottleneck is I/O wait, lock sleep, or off-CPU blocking (use off-CPU eBPF tracing instead of on-CPU sampling).

## Steps
1. Install matching kernel tools (`linux-tools-$(uname -r)`) and ensure target binaries are compiled with debug symbols and frame pointers (`-fno-omit-frame-pointer`) or DWARF unwind info (`--call-graph dwarf`).
2. Check kernel permission knobs (`sysctl kernel.perf_event_paranoid` and `kernel.kptr_restrict`)—prefer running with `sudo` without changing sysctl defaults (or restore any temporary dev-box sysctl tweak immediately afterward).
3. Sample CPU stacks at a non-harmonic frequency (99 Hz avoids lockstep with 100 Hz timers) for a bounded window: `sudo perf record -F 99 -p <PID> -g -o perf.data -- sleep 30` (add `--call-graph dwarf,16384` if binaries omit frame pointers).
4. Ensure read permissions match the recorded `perf.data` (e.g., run `sudo perf script -i perf.data`), then collapse stacks and render the interactive SVG via `stackcollapse-perf.pl | flamegraph.pl > cpu.svg` or `inferno-collapse-perf | inferno-flamegraph`.
5. Read the SVG correctly: WIDTH equals total on-CPU sample percentage (ignore horizontal alphabetical order and color), scan top plateaus (wide flat tops) for the functions directly executing CPU instructions, and trace downward to see which callers invoked them.

## Pitfalls
- Misreading horizontal order in a flame graph as a chronological timeline—the X-axis is sorted alphabetically to merge identical stacks, NOT by time.
- Seeing `[unknown]` frames because symbols were stripped or frame pointers were omitted (`-fomit-frame-pointer`) without passing `--call-graph dwarf`.
- Profiling a Java/Node.js JIT workload without perf-map symbols (`--perf-basic-prof` in Node or `perf-map-agent`/JFR in JVM), producing unreadable hex addresses.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
