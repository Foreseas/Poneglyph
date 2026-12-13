---
name: scope-kubernetes-rbac
description: "use this when a workload or CI job gets Forbidden or has excessive Kubernetes permissions. Audit indirect group grants, scope Roles and RoleBindings and test both allowed and denied API requests."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "rbac, kubernetes, service-accounts, authorization, least-privilege"
  example-task: "Let a job read one named ConfigMap in another namespace without listing ConfigMaps or reading Secrets."
---

# Scope Kubernetes RBAC to one workload

## When to use

Record the authenticated subject, groups, verb, API group, resource, subresource, name and target namespace from the actual request. Investigate authentication for 401 and admission policy if authorization succeeds but a write is rejected.

## Prerequisites

Use kubectl with `rbac.authorization.k8s.io/v1`, access to inspect bindings and permission to grant the proposed rules. Impersonation requires explicit privileges on the user and groups. Otherwise run checks with the workload's credentials in its own environment.

## Decision table

| Situation | Action |
| --- | --- |
| Namespaced access | Bind a Role or reusable ClusterRole with a RoleBinding in the target namespace. |
| Cluster-scoped resource or all namespaces | Require justification for a narrowly defined ClusterRole and ClusterRoleBinding. |
| One known object | Use `get` with `resourceNames`. Check whether the client actually lists or watches. |
| Pod logs or exec | Model `pods/log` and `pods/exec` separately. Avoid granting exec for log access. |

## Steps / commands

1. Verify `kubectl config current-context`. Inspect `kubectl get rolebindings -A -o yaml` and `kubectl get clusterrolebindings -o yaml`. Match subjects including groups. Resolve each `roleRef` and examine effective rules, including aggregated ClusterRoles.
2. Example with an existing `jobs/reader` ServiceAccount and a target ConfigMap `reports/settings`. Run checks before and after the change. Include group grants explicitly when impersonating.

```bash
who=(--as=system:serviceaccount:jobs:reader --as-group=system:authenticated
     --as-group=system:serviceaccounts --as-group=system:serviceaccounts:jobs)
kubectl auth can-i get configmaps/settings -n reports "${who[@]}"
kubectl auth can-i get configmaps/other -n reports "${who[@]}"
kubectl auth can-i list configmaps -n reports "${who[@]}"
kubectl auth can-i get secrets -n reports "${who[@]}"
kubectl auth can-i get configmaps/settings -n default "${who[@]}"
```

3. Render into a clean working directory. Inspect subjects and names before applying.

```sh
kubectl -n reports create role read-settings --verb=get --resource=configmaps \
  --resource-name=settings --dry-run=client -o yaml > role.yaml
kubectl -n reports create rolebinding read-settings --role=read-settings \
  --serviceaccount=jobs:reader --dry-run=client -o yaml > binding.yaml
kubectl diff -f role.yaml -f binding.yaml
```

4. Diff exit 1 means differences, greater than 1 means failure. After review run `kubectl apply -f role.yaml -f binding.yaml`. Set the job pod template's `spec.serviceAccountName` to `reader`. For federated CI bind the actual authenticated user or group instead.

## Pitfalls

- RBAC grants add together. A restrictive binding cannot cancel a broad group grant. Workload creation, token issuance, `bind`, `escalate` and `impersonate` can confer indirect access.
- `resourceNames` cannot constrain top-level create or deletecollection. Named list/watch requires a matching `metadata.name` field selector. Informers often request an unfiltered collection.

## Result format

Return the subject and verb/resource matrix, granting bindings and observed answers. For this isolated example expect yes, no, no, no, no. Each denial exits nonzero, so record each result separately. Confirm a real named read from the workload without displaying its contents.

## Failure cases

- If a negative check succeeds, locate the broader grant and assess other subjects before narrowing it. A denied impersonation request says nothing about workload access.
- `roleRef` is immutable. Review and replace the binding deliberately, accounting for any overlap or access gap. Never escalate to cluster-admin to resolve a namespace error.

## Sources

- [RBAC rules, binding scope and restrictions](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)
- [ServiceAccount identities and groups](https://kubernetes.io/docs/reference/access-authn-authz/authentication/)
- [Authorization probes](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_auth/kubectl_auth_can-i/)
- [RBAC escalation risks](https://kubernetes.io/docs/concepts/security/rbac-good-practices/)
- [kubectl diff exit codes](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_diff/)
- [Named resource role generation](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_create/kubectl_create_role/)
