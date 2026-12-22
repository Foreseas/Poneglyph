# Use tmux for persistent sessions: background

## Notes
The tmux server keeps running after the SSH client disconnects.

## Result format
Session name, command, log path, end state.

## Failure cases
- "no sessions": server restarted or other user; check sudo/user.
- Wrong window size after attaching from another device: `tmux attach -d` resizes to your terminal—note that `-d` forcibly **disconnects other attached clients** (warn collaborators first).

## Sources (checked 2026-12-21)
- tmux manual page (man.openbsd.org/tmux)
- tmux wiki, Getting Started (github.com/tmux/tmux/wiki)
- Primary guidance reference: https://man.openbsd.org/OpenBSD-5.1/tmux.1
