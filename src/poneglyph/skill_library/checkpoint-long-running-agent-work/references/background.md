# Checkpoint long-running agent work: background

## Notes
Interactive environments restart for many reasons (timeouts, memory limits, updates). File-based checkpoints plus hashes make results reproducible and verifiable later.

## Result format
A results log (item | output file | sha256 | status | time) and resumable script structure.

## Failure cases
- Disk full: check space before long runs.
- Checksum mismatch: the file changed or is truncated; regenerate.
- Background job orphaned: record its PID and check it before starting another.

## Sources (checked 2026-12-17)
- GNU coreutils manual, nohup and sha256sum (gnu.org/software/coreutils/manual)
- General operational and practitioner experience
