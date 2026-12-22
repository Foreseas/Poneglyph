---
name: use-tmux-for-persistent-sessions
description: "use this when you run long tasks on remote servers over SSH and need sessions that survive disconnects, with named sessions, windows, panes, scrollback, copy mode and logging in tmux. Not for terminal emulator theming."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "tmux, terminal, ssh, remote-work, cli"
  example-task: "Keep a 3-hour database import running when the laptop goes to sleep and reattach later."
---
# Use tmux for persistent sessions

## When to use / not
- Use for remote shells and long jobs.
- Not for job scheduling (see schedule-jobs-with-systemd-timers).

## Steps
1. Start a named session: tmux new -s import; run the job inside.
2. Detach with Ctrl-b d; reattach from any SSH login with tmux attach -t import; list with tmux ls.
3. New window Ctrl-b c, split panes Ctrl-b % (side) and Ctrl-b " (stacked), move with Ctrl-b arrow.
4. Scroll with `Ctrl-b [` then PageUp; add `set -g history-limit 50000` in `~/.tmux.conf` (applies to newly created panes/windows, not existing ones).
5. Log output safely with restricted permissions (`umask 077` / `chmod 600` on log files so secrets/terminal output aren't world-readable): `tmux pipe-pane -o 'cat >> ~/import.log'` or `tee` inside the command.
6. Kill when done: tmux kill-session -t import.

## Pitfalls
- Starting tmux inside tmux: prefix keys get confusing; check $TMUX first.
- Assuming tmux survives reboots: it does not; use a service for that.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
