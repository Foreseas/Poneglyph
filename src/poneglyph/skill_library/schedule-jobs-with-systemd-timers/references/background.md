# Schedule jobs with systemd timers: background

## Notes
`Persistent=true` applies to calendar (`OnCalendar=`) timers and runs a single catch-up execution after downtime (even if multiple scheduled intervals were missed).

## Result format
Unit files, next run time, test journal excerpt.

## Failure cases
- Timer listed but never runs: service fails; check journal.
- User timer stops after logout: enable linger.

## Sources (checked 2026-12-21)
- systemd.timer(5) (freedesktop.org/software/systemd/man)
- systemd.time(7), calendar events (freedesktop.org)
- Primary guidance reference: https://man7.org/linux/man-pages/man5/systemd.timer.5%40%40systemd.html
