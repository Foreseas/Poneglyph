---
name: harden-dockerfiles-with-non-root-users-and-read-only-filesystems
description: "use this when shipping production container images and needing practical Dockerfile and runtime hardening — multi-stage minimal images, pinned base digests, non-root numeric UIDs, dropped Linux capabilities, and read-only root filesystems — without breaking app startup. Not for beginner Docker syntax."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, docker, containers, security, linux, hardening"
  example-task: "Harden a Node/Python production Dockerfile and Compose/Kubernetes spec to run as UID 10001 on a read-only root filesystem with Compose `cap_drop: [ALL]` or Kubernetes `capabilities: {drop: [\"ALL\"]}`."
---
# Harden Dockerfiles with non-root users and read-only filesystems

## When to use / not
- Use before deploying any internet-facing or multi-tenant container image to production.
- Not for basic 'how to write your first Dockerfile' tutorials.

## Steps
1. **Use multi-stage builds with minimal runtime images pinned by digest:** compile/install build dependencies in a `builder` stage and copy ONLY runtime artifacts into a slim/distroless/alpine runtime image pinned by `@sha256:...` digest so compilers, `curl`, and build secrets never ship to production.
2. **Create and switch to an explicit numeric non-root `USER`:** create a dedicated low-privilege user (e.g. `UID 10001`), `COPY --chown=10001:10001` app files owned cleanly, and end with `USER 10001:10001` (numeric UID lets Kubernetes `runAsNonRoot: true` verify it statically).
3. **Never bake secrets into layers or `ENV`/`ARG`:** use BuildKit secret mounts (`RUN --mount=type=secret,id=...`) for private package registries during build and inject runtime secrets via orchestrator secret mounts/env at runtime.
4. **Run with a read-only root filesystem (`--read-only` / `readOnlyRootFilesystem: true`):** mount explicit size-capped `tmpfs` volumes ONLY for paths the app legitimately writes to (e.g., `/tmp`, `/var/cache/nginx`); this blocks writes to read-only filesystem paths (explicitly mounted writable volumes and `tmpfs` mounts remain writable, so keep them `noexec,nosuid,nodev` where possible).
5. **Drop all Linux capabilities and block privilege escalation:** use `--cap-drop=ALL` in `docker run`, `cap_drop: [ALL]` in Compose, or `securityContext.capabilities: {drop: ["ALL"]}` in Kubernetes alongside `no-new-privileges:true` / `allowPrivilegeEscalation: false` (bind an unprivileged port like `8080` instead of adding `NET_BIND_SERVICE`).

## Pitfalls
- Passing an API key via `ARG SECRET=...` — `ARG` values remain visible forever in `docker history` image metadata.
- Setting `USER appuser` by name instead of numeric `USER 10001` — Kubernetes `runAsNonRoot` rejects string usernames because it cannot verify the UID without inspecting `/etc/passwd`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
