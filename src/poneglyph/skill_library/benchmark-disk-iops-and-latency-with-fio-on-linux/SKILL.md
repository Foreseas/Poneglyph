---
name: benchmark-disk-iops-and-latency-with-fio-on-linux
description: "use this when measuring realistic NVMe, SSD, or cloud-block-storage IOPS, throughput, and p99 latency on Linux using `fio` with `direct=1` without accidentally overwriting live data partitions or benchmarking RAM page cache. Not for database query-level benchmarking."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, linux, fio, storage-benchmarking, performance"
  example-task: "Run a safe non-destructive 4K random read/write `fio` benchmark on a test file in `/mnt/data` to check cloud volume IOPS and p99 latency."
---
# Benchmark disk IOPS and latency with fio on Linux

## When to use / not
- Validating cloud EBS/PD volume performance, comparing NVMe drives, or diagnosing suspected storage latency bottlenecks.
- Running `fio` directly against a mounted raw block device (`/dev/nvme0n1`) with write workloads—THAT PERMANENTLY DESTROYS THE FILESYSTEM.

## Steps
1. NEVER pass a mounted raw block device (`/dev/sdX`, `/dev/nvmeXnY`) to a write test—first verify the target mount point, free disk space, and current I/O load, create a private new test directory (e.g., `mktemp -d /mnt/target/fio-XXXXXX`), and point `--filename` at a fresh scratch file inside it (only test raw unmounted blank disks intentionally).
2. Always set `--direct=1` (`O_DIRECT`) so `fio` bypasses the Linux RAM page cache and measures real storage media instead of memory speed; size the test file larger than the specific drive's write/SLC cache (4–10 GB is only a starting point—large NVMe caches may require much larger working sets to saturate).
3. Choose realistic workload profiles: 4K random read/write (`--bs=4k --rw=randrw --rwmixread=70 --ioengine=io_uring` or `libaio --iodepth=32 --numjobs=4`) for database IOPS, and 1M sequential (`--bs=1M --rw=read`/`write`) for backup/streaming throughput.
4. Include `--ramp_time=10 --runtime=60 --time_based --group_reporting` to exclude initial ramp-up spikes, and extend runtime well past the device's or cloud volume's burst-credit window when measuring true sustained steady-state performance (60 seconds alone does not prove caches or burst credits are exhausted).
5. Inspect BOTH IOPS/BW AND completion latency percentiles (`clat percentiles`: p50, p95, p99, p99.9)—a drive with high average IOPS can still stall apps if p99 latency spikes to 50 ms.
6. Remove only the scratch file and temporary directory created by your run immediately after finishing so production disk space is not consumed.

## Pitfalls
- Omitting `--direct=1` and celebrating 200,000 IOPS when you actually just benchmarked Linux RAM page cache.
- Running `--filename=/dev/sdb --rw=randwrite` on a disk containing data—instant irreversible data loss.
- Running a 5-second test on a cloud volume with burst credits or a consumer SSD's fast SLC cache, hiding severe sustained-write throttling.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
