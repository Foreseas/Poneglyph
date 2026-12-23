# Handle ETXTBSY and atomic binary replacement on Linux: background

## Notes
On Linux, `ETXTBSY` (errno 26) occurs either when opening a running binary for writing or when executing a file that still has an open writable file descriptor.

## Result format
Zero-downtime atomic binary swaps and flake-free execution of freshly written binaries.

## Failure cases
- `EXDEV` on rename: place the temporary file in the exact same directory as the destination binary.
- Persistent `ETXTBSY` after retries: inspect open file descriptors with `lsof` or `/proc/*/fd` to locate a leaked writable handle.

## Sources (checked 2026-12-23)
- Linux man-pages `execve(2)` and `rename(2)` (https://man7.org/linux/man-pages/man2/execve.2.html)
- Linux man-pages `fsync(2)` — Directory Durability After `rename(2)` (https://man7.org/linux/man-pages/man2/fsync.2.html)
