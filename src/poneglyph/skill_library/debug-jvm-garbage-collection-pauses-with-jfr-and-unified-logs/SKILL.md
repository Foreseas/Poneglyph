---
name: debug-jvm-garbage-collection-pauses-with-jfr-and-unified-logs
description: "use this when diagnosing long Stop-The-World (STW) garbage collection pauses in Java 17/21 services using Unified GC Logging (`-Xlog:gc*`) and Java Flight Recorder (JFR). Not for initial heap-size container formula math."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "performance, java, jvm, gc, troubleshooting"
  example-task: "Capture a 2-minute JFR recording and analyze `-Xlog:gc*,safepoint` to eliminate 1.8-second G1GC humongous allocation stalls."
---
# Debug JVM garbage collection pauses with JFR and unified logs

## When to use / not
- A Java application exhibits periodic tail-latency spikes, heartbeat timeouts, or high GC CPU overhead.
- The JVM is crashing with `OutOfMemoryError: Java heap space` before pausing (capture a heap dump with `-XX:+HeapDumpOnOutOfMemoryError` and inspect retained sets in Eclipse MAT).

## Steps
1. Enable low-overhead Unified GC + Safepoint logging in Java 17/21: `-Xlog:gc*,safepoint:file=/var/log/app/gc.log:time,uptime,level,tags:filecount=5,filesize=20M` (never skip `safepoint`, which reveals whether pauses are GC or time-to-safepoint).
2. Capture a live production-safe Java Flight Recorder profile without restarting using a private, unique output path (e.g., `mktemp -d` under a restricted app directory rather than a fixed `/tmp/gc.jfr`): `jcmd <PID> JFR.start name=gc-check settings=profile duration=120s filename="$JFR_DIR/gc-$(date +%s).jfr"` (typically low overhead).
3. Inspect pause causes in the GC log and JDK Mission Control (JMC): distinguish normal Young Evacuations from Full GCs, G1 `To-space exhausted` (allocation rate outpacing concurrent mark), Humongous allocations (>50% of G1 region size), or Metaspace/System.gc() triggers.
4. Compare `Real` vs `User` vs `Sys` time on every pause line: high `Sys` or `Real >> User` indicates OS swapping, CPU throttling (CFS quota), or disk I/O blocking GC log writes—NOT a pure heap algorithm problem.
5. Fix the measured bottleneck first (reduce allocation rate/humongous buffers, disable explicit `System.gc()` with `-XX:+DisableExplicitGC` if safe, tune G1 region size `-XX:G1HeapRegionSize`, or evaluate Generational ZGC—`-XX:+UseZGC -XX:+ZGenerational` on JDK 21–22, default ZGC mode on JDK 23+—for low-latency pause targets without assuming a hard pause guarantee) and verify with another JFR capture.

## Pitfalls
- Blindly copying dozens of obsolete JDK 8 CMS flags (`-XX:+UseConcMarkSweepGC`, `-XX:+PrintGCDetails`) onto JDK 17/21 where they fail to start or degrade G1GC.
- Ignoring `Real > User` pause times caused by container CPU throttling or Linux swap thrashing while tweaking heap ratios fruitlessly.
- Tuning GC pauses without checking allocation rate—cutting unnecessary object allocations in hot code often shrinks GC pauses far more than any JVM flag.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
