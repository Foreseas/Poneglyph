---
name: reload-kubernetes-config-and-secrets
description: "Use this when applications in Kubernetes keep using old ConfigMap or Secret values after updates, or secrets are handled insecurely. Covers env vars vs volume mounts update behavior, subPath not updating, rollout triggers via checksum annotations, immutable ConfigMaps, and external secret operators."
metadata:
  version: "1.0.0"
  tags: "kubernetes-configmap, kubernetes-secrets, config-reload, subpath, external-secrets, rollout, checksum-annotation"
  example-task: "We updated a ConfigMap but pods still use old values; one pod sees the new file, others do not. Make config changes roll out predictably."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Reload kubernetes config and secrets

## Decision table

| Situation | Do |
| --- | --- |
| Config consumed as env vars | never updates; trigger a rollout (checksum annotation, kubectl rollout restart) |
| Mounted as volume | kubelet updates files eventually (up to a minute+); app must re-read; subPath mounts never update |
| Predictable rollouts | immutable ConfigMaps with versioned names (Kustomize configMapGenerator hash suffix) |
| Secrets from a vault | External Secrets Operator or CSI secrets store; enable etcd encryption at rest |

## Commands and code

```yaml
spec:
  template:
    metadata:
      annotations:
        checksum/config: {{ include (print $.Template.BasePath "/configmap.yaml") . | sha256sum }}
# kubectl rollout restart deployment/api
# kustomize: configMapGenerator creates app-config-<hash>, changing pods on content change
```

## Pitfalls

- Secrets are base64, not encrypted; anyone with get secret in the namespace reads them.
- Apps watching mounted files must handle the symlink swap (..data) used for atomic updates.
- Hot reload means half the fleet may run new config while others run old; prefer rollouts with health checks.
- Large config in env vars shows up in process listings and crash dumps.
