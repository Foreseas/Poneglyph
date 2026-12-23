# Configure logrotate and journald retention caps on Linux: background

## Notes
Using `delaycompress` leaves the most recent rotated file (`.1`) uncompressed so active log tailers or slow post-rotation reloaders do not read half-gzipped data.

## Result format
Active `journald` retention drop-in, dry-run-verified `/etc/logrotate.d/<app>` rule, reclaimed disk space, and active `logrotate.timer`.

## Failure cases
- `df -h` still shows 100% full after deleting logs—run `sudo lsof +L1` to find processes holding deleted open log files and reload/restart them cleanly.
- `logrotate` skips rotation with `skipping ... because parent directory has insecure permissions`—add `su <owner> <group>` inside the logrotate block.
- Logs grow faster than daily rotation—invoke `logrotate` hourly via a custom timer or switch the app to write to stdout/journald with `SystemMaxUse`.

## Sources (checked 2026-12-23)
- journald.conf(5) Official systemd Manual: https://www.freedesktop.org/software/systemd/man/latest/journald.conf.html
- logrotate(8) Linux Manual Page: https://man7.org/linux/man-pages/man8/logrotate.8.html
- journalctl(1) Vacuuming and Disk Usage Manual: https://www.freedesktop.org/software/systemd/man/latest/journalctl.html
