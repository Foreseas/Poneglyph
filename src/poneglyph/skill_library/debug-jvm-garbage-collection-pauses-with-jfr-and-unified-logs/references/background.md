# Debug JVM garbage collection pauses with JFR and unified logs: background

## Notes
Generational ZGC (enabled via `-XX:+UseZGC -XX:+ZGenerational` on JDK 21–22 and default for ZGC on JDK 23+) trades extra CPU and memory headroom for very short concurrent pauses, though actual pause times still depend on allocation rate and headroom.

## Result format
Parsed GC/safepoint log summary (pause p95/p99, cause breakdown, Real vs User check), JFR top allocation call sites, and verified before/after pause-time reduction.

## Failure cases
- Frequent `Evacuation Failure` / `To-space exhausted` in G1—lower `-XX:InitiatingHeapOccupancyPercent` (or give more heap headroom) so concurrent marking finishes before old-gen fills.
- Long `Time to Safepoint (TTSP)` in safepoint logs—look for counted loops (`int` loop counters) or JNI calls preventing threads from reaching safepoints, or file I/O blocking GC log writes.
- Humongous allocations fragmenting G1 regions—increase `-XX:G1HeapRegionSize` (power of 2 up to 32M) or pool/chunk oversized byte arrays.

## Sources (checked 2026-12-23)
- Oracle JDK 21 Garbage Collection Tuning Guide (G1GC & ZGC): https://docs.oracle.com/en/java/javase/21/gctuning/introduction-garbage-collection-tuning.html
- Oracle JDK 21 Unified JVM Logging (`-Xlog`) Specification: https://docs.oracle.com/en/java/javase/21/docs/specs/man/java.html#enable-logging-with-the-jvm-unified-logging-framework
- Oracle JDK 21 `jcmd` Command Reference (JFR.start / GC diagnostics): https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html
