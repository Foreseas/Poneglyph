# Harden Linux systemd services with sandboxing directives: background

## Notes
Apply directives incrementally and test after each group so any missing path or syscall permission is immediately obvious in `journalctl`.

## Result format
Least-privilege systemd unit with a low exposure score and all required service functions verified independently via end-to-end tests.

## Failure cases
- Service terminated by signal `SIGSYS` (signal 31, not a normal process exit code): `SystemCallFilter` blocked a required syscall; inspect `journalctl` / `auditd` and allow only the specific needed syscall group.
- `Read-only file system` errors: add the required writable directory to `StateDirectory=` or `ReadWritePaths=`.

## Sources (checked 2026-12-23)
- systemd `systemd.exec(5)` Sandboxing Directives (https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)
- systemd `systemd-analyze(1)` Security Assessment (https://www.freedesktop.org/software/systemd/man/latest/systemd-analyze.html)
