---
name: harden-container-runtime-security
description: "Use this when running containers in Docker or Kubernetes with least privilege. Covers non-root users, read-only root filesystem, dropping Linux capabilities, no-new-privileges, seccomp default profiles, avoiding privileged mode and docker.sock mounts, and Kubernetes securityContext and Pod Security Admission levels."
metadata:
  version: "1.0.1"
  tags: "container-security, securitycontext, non-root, capabilities, seccomp, pod-security-admission, docker"
  example-task: "Our pods run as root with the default profile and one mounts /var/run/docker.sock. Harden them to the restricted Pod Security level."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Harden container runtime security

## Decision table

| Situation | Do |
| --- | --- |
| Image | USER with numeric uid in Dockerfile; files owned by root but readable |
| Pod | runAsNonRoot, allowPrivilegeEscalation false, capabilities drop ALL, seccompProfile RuntimeDefault, readOnlyRootFilesystem |
| App needs to write | mount emptyDir for /tmp and cache paths |
| Needs to bind port < 1024 | listen on 8080 instead of adding NET_BIND_SERVICE |
| Namespace enforcement | label pod-security.kubernetes.io/enforce=restricted |

## Commands and code

```yaml
securityContext:
  runAsNonRoot: true
  runAsUser: 10001
  allowPrivilegeEscalation: false
  readOnlyRootFilesystem: true
  capabilities: { drop: ["ALL"] }
  seccompProfile: { type: RuntimeDefault }
# kubectl label ns app pod-security.kubernetes.io/enforce=restricted --overwrite
# docker run --read-only --cap-drop ALL --security-opt no-new-privileges --user 10001 img
```

## Pitfalls

- runAsNonRoot with an image USER given by name is admitted, but the kubelet refuses to start the container because it cannot verify a non-numeric user; use a numeric uid (image USER or runAsUser).
- Mounting docker.sock is root on the host; use rootless builders (BuildKit rootless, kaniko) instead.
- PodSecurityPolicy was removed in Kubernetes 1.25; use Pod Security Admission or a policy engine.
- Read-only root breaks apps that write PID or temp files; find paths with a test run and mount emptyDirs.
