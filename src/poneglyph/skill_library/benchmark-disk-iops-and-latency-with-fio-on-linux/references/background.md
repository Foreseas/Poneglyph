# Benchmark disk IOPS and latency with fio on Linux: background

## Notes
On Linux 5.1+, `--ioengine=io_uring` delivers lower CPU overhead than `libaio` for fast NVMe drives; add `--output-format=json` to archive comparable benchmark reports.

## Result format
JSON/text `fio` summary reporting sustained IOPS, MB/s bandwidth, and p50/p95/p99 `clat` latency, with scratch file cleaned up.

## Failure cases
- `fio` fails with `ioengine io_uring not found`—fall back to `--ioengine=libaio` (install `libaio` package) or `psync` for single-depth latency tests.
- Write IOPS collapse after 20 seconds—you hit SSD SLC cache exhaustion or cloud EBS burst-credit depletion; report sustained post-ramp numbers.
- Benchmark disrupts live production queries—never run heavy write `fio` jobs on an active production database volume; test on an identical provisioned scratch volume.

## Sources (checked 2026-12-23)
- fio Official Documentation (HOWTO and Parameters): https://fio.readthedocs.io/en/latest/fio_doc.html
- AWS EBS Benchmarking Volumes with fio Guidance: https://docs.aws.amazon.com/ebs/latest/userguide/benchmark_procedures.html
- Google Cloud Persistent Disk Performance Benchmarking with fio: https://cloud.google.com/compute/docs/disks/benchmarking-pd-performance
