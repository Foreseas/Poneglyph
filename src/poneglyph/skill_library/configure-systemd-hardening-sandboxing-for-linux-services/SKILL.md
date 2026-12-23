---
name: configure-systemd-hardening-sandboxing-for-linux-services
description: "use this when tightening the security blast radius of a Linux systemd service unit using DynamicUser, ProtectSystem, PrivateTmp, CapabilityBoundingSet, and systemd-analyze security scoring. Not for Docker-only container runtimes."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, linux, systemd, security, hardening, ops"
  example-task: "A network-facing daemon runs as root in a systemd unit; apply least-privilege sandboxing directives and verify with `systemd-analyze security`."
---
# Harden Linux systemd services with sandboxing directives

## When to use / not
- Use on any long-running Linux daemon or web service managed by systemd to restrict filesystem, privilege, and syscall access.
- Not for container runtimes without systemd or privileged system daemons that require full root capabilities.

## Steps
1. Baseline the unit's current exposure score with `systemd-analyze security myapp.service` (substituting your unit name).
2. Drop root privileges by running under a dedicated unprivileged `User=`/`Group=` (or `DynamicUser=yes` with `StateDirectory=` for ephemeral/stateless services) and set `NoNewPrivileges=yes`.
3. Lock down the filesystem: add `ProtectSystem=strict`, `ProtectHome=yes`, `PrivateTmp=yes`, `PrivateDevices=yes`, and explicitly allowlist only needed writable paths via `ReadWritePaths=` or `StateDirectory=`/`LogsDirectory=`.
4. Restrict kernel and network surface: set `CapabilityBoundingSet=` empty to cap privileges (if a non-root service must bind port <1024, prefer systemd **socket activation** or explicitly grant `AmbientCapabilities=CAP_NET_BIND_SERVICE` alongside `CapabilityBoundingSet=CAP_NET_BIND_SERVICE`), plus `ProtectKernelTunables=yes`, `ProtectKernelModules=yes`, `ProtectControlGroups=yes`, `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX`, and `SystemCallFilter=@system-service`.
5. Apply changes via `systemctl edit <service>` (drop-in override), reload and restart (`systemctl daemon-reload && systemctl restart <service>`), verify functionality and logs (`journalctl -u <service>`), and re-check `systemd-analyze security`.

## Pitfalls
- Enabling `ProtectSystem=strict` without declaring `ReadWritePaths=` or `StateDirectory=` for the app's data/SQLite directory — causes immediate `EROFS` write failures.
- Editing vendor files in `/usr/lib/systemd/system/` directly instead of `/etc/systemd/system/` drop-ins — overwritten on package updates.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
