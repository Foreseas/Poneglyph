# Guard cron scripts with flock lockfiles to prevent overlapping runs: background

## Notes
`flock` works on local Linux filesystems; avoid placing `flock` lockfiles on legacy NFS mounts where file locking semantics can be unreliable.

## Result format
Cron entry or script wrapped in `flock -n` + `timeout` with verified non-overlapping test run.

## Failure cases
- Overlap skips happen frequently: the job is outgrowing its interval—profile and optimize the job, widen the interval, or alert when skips exceed a threshold.
- macOS/BSD environment lacks util-linux `flock`: use `lockf` (BSD/macOS) or a Python `fcntl.flock` wrapper.

## Sources (checked 2026-12-23)
- util-linux `flock(1)` manual page (https://www.man7.org/linux/man-pages/man1/flock.1.html)
- GNU Coreutils `timeout(1)` manual page (https://www.gnu.org/software/coreutils/manual/html_node/timeout-invocation.html)
