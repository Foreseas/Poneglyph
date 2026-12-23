# Harden Dockerfiles with non-root users and read-only filesystems: background

## Notes
Combining non-root numeric UIDs, read-only root filesystems, and dropped capabilities reduces post-exploitation write surface on read-only paths and limits privilege escalation.

## Result format
A hardened multi-stage Dockerfile and runtime security context running non-root with read-only rootfs and dropped capabilities.

## Failure cases
- App crashes on startup with `EROFS: read-only file system`: check which cache/PID/temp path it writes to (e.g. `/tmp`, `/.cache`) and redirect it to a size-limited `tmpfs` mount (`--tmpfs /tmp:rw,noexec,nosuid,size=64m`).
- Server fails to bind port 80/443 as non-root: configure the app to listen on `8080` and terminate port 80/443 at your reverse proxy or ingress controller.

## Sources (checked 2026-12-23)
- OWASP Docker Security Cheat Sheet (https://cheatsheetseries.owasp.org/cheatsheets/Docker_Security_Cheat_Sheet.html)
- Docker Compose Services Reference (`cap_drop`, `read_only`, `security_opt`) (https://docs.docker.com/reference/compose-file/services/)
