# Set up systemd socket activation and watchdog restarts: background

## Notes
Socket activation + `sd_notify` watchdog queues incoming connections during brief restarts and automates deadlock recovery directly through systemd (active in-flight connections still require graceful draining).

## Result format
Verified `.service` and `.socket` unit files with `Type=notify`, `WatchdogSec`, bounded restarts, and systemd sandboxing.

## Failure cases
- Service times out on startup (`start operation timed out`): `Type=notify` waits for `READY=1`; verify the app actually calls `sd_notify('READY=1')` and `NotifyAccess=main` (or `all`) matches the notifying PID.
- Daemon cannot read the passed socket FD: confirm the app uses native systemd socket-activation APIs (`sd_listen_fds(3)` / `LISTEN_FDS`, where passed descriptors **start at FD 3**—e.g., Go `coreos/go-systemd/activation` or `gunicorn --bind fd://3`—not `fd://0`, which is stdin).

## Sources (checked 2026-12-23)
- systemd Manual: systemd.service(5) — WatchdogSec & Type=notify (https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)
- systemd Manual: `sd_listen_fds(3)` Socket Activation (https://www.freedesktop.org/software/systemd/man/247/sd_listen_fds.html)
