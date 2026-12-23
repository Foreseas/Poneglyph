---
name: set-up-systemd-socket-activation-and-watchdog-restarts
description: "use this when deploying a long-running Linux daemon under `systemd` and wanting zero-downtime socket handoff (or binding port 80/443 as non-root via `.socket` units), active liveness monitoring via `WatchdogSec=`, and clean bounded restart backoff so deadlocked services self-heal without crash-loop storms. Not for Kubernetes pods."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, linux, systemd, operations, reliability, services"
  example-task: "Configure a `systemd` `.service` + `.socket` unit for a Go/Python web daemon with `Type=notify`, `WatchdogSec=30s`, and bounded `Restart=on-failure`."
---
# Set up systemd socket activation and watchdog restarts

## When to use / not
- Use on Linux VMs and bare-metal servers managing production background daemons or HTTP servers with `systemd`.
- Not for containerized workloads managed by Kubernetes/ECS probes.

## Steps
1. **Use `Type=notify` + `WatchdogSec=` to detect frozen/deadlocked services:** plain `Restart=on-failure` only restarts a process if it *exits* — a deadlocked daemon stays 'active' forever. Set `Type=notify` and `WatchdogSec=30s`, and have the app send `READY=1` on startup and `WATCHDOG=1` every `~10-15s` (half `WatchdogSec`) via `sd_notify` ONLY when its internal event loop/health check is healthy.
2. **Bound restart loops in the right sections:** place `Restart=on-failure` and `RestartSec=2s` (or `RestartSteps=`/`RestartMaxDelaySec=` on systemd >=254) under **`[Service]`**, and place `StartLimitIntervalSec=60` and `StartLimitBurst=5` under **`[Unit]`** so a broken config does not spin 100 % CPU.
3. **Use `.socket` activation for unprivileged port binding and queued restarts:** create `myapp.socket` (`ListenStream=0.0.0.0:443`, `Accept=no`) paired with `myapp.service` running as a non-root `User=myapp` — `systemd` binds the privileged socket, passes file descriptor `3` (`LISTEN_FDS=1`) to the daemon, and buffers incoming connections during quick restarts.
4. **Add basic systemd sandboxing directives:** set `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `PrivateTmp=yes`, and `ReadWritePaths=/var/lib/myapp` to lock down the service cleanly.
5. **Verify both units and test recovery safely:** run `systemd-analyze verify myapp.socket myapp.service`, `sudo systemctl daemon-reload`, and `systemctl enable --now myapp.socket`; test watchdog recovery with `SIGSTOP` **only on a disposable staging/test instance** (never freeze a live production worker) and confirm `systemd` restarts it after `WatchdogSec`.

## Pitfalls
- Sending `WATCHDOG=1` from a completely separate background timer thread while the main request handler is deadlocked — defeats the purpose of liveness checking.
- Putting `StartLimitIntervalSec` inside `[Service]` instead of `[Unit]` on modern systemd — triggers deprecation warnings or ignored limits.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
