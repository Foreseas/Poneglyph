---
name: manage-helm-releases-safely
description: "use this when previewing a Helm chart upgrade, choosing atomic rollback flags for Helm 3 or 4, managing values and history, or recovering a failed release without losing application data."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "helm-releases, helm-upgrade, helm-diff, rollback, kubernetes"
  example-task: "Upgrade the web release, show the diff first and roll back if its migration or health check fails."
---

# Manage Helm releases safely

## When to use

Use for an existing release. Identify the namespace, last good revision, chart version, authoritative values and owner. For a GitOps-managed release coordinate through its reconciler to avoid a competing rollout.

## Prerequisites

Use kubectl, Bash, Helm and a reviewed compatible helm-diff plugin for `helm diff`. Check `helm version --short`, `helm upgrade --help` and `helm diff upgrade --help`. Use a private terminal. Set `rel`, `ns`, `chart` and exact `ver`.

## Decision table

| Situation | Action |
| --- | --- |
| Helm 3 with listed flags | `--atomic` enables wait and attempts rollback when the upgrade fails. |
| Helm 4 | Use `--rollback-on-failure --wait=watcher`. Confirm the local wait strategy. |
| New chart defaults plus complete overrides | Use `--reset-values -f values.yaml` consistently for preview and rollout. |
| Irreversible hook, schema change or volume replacement | Pause for a compatible migration, independent backup and tested data recovery. |

## Steps / commands

1. Run `kubectl config current-context`, `helm status "$rel" -n "$ns"` and `helm history "$rel" -n "$ns"`. Record `good` as a known healthy revision. Compare `helm get values "$rel" -n "$ns"` with reviewed overrides and new defaults privately.
2. Check for pending operations. Pin the chart artifact and use the same inputs throughout. Confirm the client supports server dry run and secret hiding before previewing.

```bash
opts=(-n "$ns" --version "$ver" --reset-values -f values.yaml)
helm diff upgrade "$rel" "$chart" "${opts[@]}" --suppress-secrets
helm upgrade "$rel" "$chart" "${opts[@]}" --dry-run=server --hide-secret
```

3. Review deletions, selector changes, hooks, service ports, readiness probes, surge capacity, disruption risk and persistent volumes. Confirm old and new binaries can coexist with the schema. Check CRDs separately. Verify a baseline application request.
4. Serialize this release's deploys. Choose exactly one policy and a timeout sized for hooks and startup.

```bash
case "$(helm version --short)" in
  v3.*) policy=(--atomic --wait) ;;
  v4.*) policy=(--rollback-on-failure --wait=watcher) ;;
  *) exit 1 ;;
esac
helm upgrade "$rel" "$chart" "${opts[@]}" "${policy[@]}" \
  --wait-for-jobs --timeout 10m --history-max 20
```

5. Verify status, history, workload rollout and application errors. If Helm succeeded but smoke tests fail, check data compatibility before `helm rollback "$rel" "$good" -n "$ns" --wait --wait-for-jobs --timeout 10m`. Rollback creates a new revision.

## Pitfalls

- `--reuse-values` can preserve obsolete settings. Helm 3 upgrade history defaults to 10 revisions. Changing the cap can prune older revisions. Increasing the limit cannot recover pruned revisions.
- Secret suppression can still expose credentials rendered into other objects. Helm's `crds/` mechanism skips existing CRDs on upgrade. Hooks may have external effects that rollback cannot undo.

## Result format

Return context, chart and revision before and after, redacted diff summary and test results. Confirm expected ready endpoints, a real user transaction and error rate through the observation window.

## Failure cases

- If a timeout triggers automatic rollback, read history and events before issuing another command. Inspect hook Job logs and failed readiness checks. A failed rollback needs separate recovery.
- For a pending release verify the deployment process has stopped. Resolve contention and recover from a known good revision when safe. Avoid deleting release records or forcing resource replacement.

## Sources

- [Helm 3 upgrade flags](https://helm.sh/docs/v3/helm/helm_upgrade/)
- [Helm 4 upgrade flags](https://helm.sh/docs/helm/helm_upgrade/)
- [Helm rollback](https://helm.sh/docs/helm/helm_rollback/)
- [helm-diff plugin options](https://github.com/databus23/helm-diff)
- [CRD lifecycle](https://helm.sh/docs/chart_best_practices/custom_resource_definitions/)
- [Hook resources](https://helm.sh/docs/topics/charts_hooks/)
- [Helm 3 revision history](https://helm.sh/docs/v3/helm/helm_history/)
