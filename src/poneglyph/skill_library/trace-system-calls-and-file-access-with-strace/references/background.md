# Trace system calls and file access with strace: background

## Notes
On hardened Linux hosts, `kernel.yama.ptrace_scope=1` restricts attaching `strace -p` to non-child processes without `CAP_SYS_PTRACE` / `sudo`.

## Result format
The exact failing syscall line (path/socket, errno, and duration) plus the confirmed root cause (missing file, wrong permissions, or blocked endpoint).

## Failure cases
- `strace: attach: ptrace(PTRACE_SEIZE): Operation not permitted`—do not routinely escalate privileges; check whether the target belongs to your own UID or `kernel.yama.ptrace_scope` policy, and use an approved scoped debugging workflow/container.
- `EACCES` even when file permissions look open—check missing execute (`+x`) bits on parent directories, `noexec` mount flags, SELinux denials (`ausearch -m avc`), or AppArmor denials (`dmesg | grep apparmor`). Only run `ldd` or `LD_DEBUG=libs` on trusted binaries (they can execute dynamic loaders).
- Process hangs inside `futex` (waiting on a userspace memory/lock address, not an FD—inspect thread stacks with `gstack`/`gdb`) or `epoll_wait` (waiting on monitored FDs—inspect via `ls -l /proc/<PID>/fd/<fd>` or `ss -p`).
- Target is latency-critical in production—switch to low-overhead eBPF tools (`opensnoop-bpfcc`, `bpftrace`) instead of ptrace.

## Sources (checked 2026-12-23)
- strace(1) Official Linux Manual Page: https://man7.org/linux/man-pages/man1/strace.1.html
- Linux Kernel Yama ptrace_scope Documentation: https://docs.kernel.org/admin-guide/LSM/Yama.html
- Linux errno(3) Error Codes Reference: https://man7.org/linux/man-pages/man3/errno.3.html
