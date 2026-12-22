# Rotate logs with logrotate: background

## Notes
`logrotate` only checks `size`/`maxsize` when its timer/cron runs (usually daily)—if logs grow rapidly between runs, shorten the timer interval or use journald/streaming rotation.

## Result format
Config, dry-run output, retention, disk usage before/after.

## Failure cases
- Nothing rotates: the state file says done today; use -f to test.
- Disk still full: lsof | grep deleted shows open deleted logs; restart app.

## Sources (checked 2026-12-21)
- logrotate(8) manual (man7.org)
- systemd.timer(5) (freedesktop.org)
