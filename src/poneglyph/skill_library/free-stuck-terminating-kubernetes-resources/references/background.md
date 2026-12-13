# Free Kubernetes resources stuck in Terminating: result format and failure cases

## Result format

Report original UID, blocker, cleanup evidence and final state. Verify deletion of that UID, healthy discovery and expected volume or external resource state. Check that a replacement is the sole active writer.

## Failure cases

- If discovery or conversion still fails, restore the API or escalate to its owner. Keep cleanup controllers available until the last instance disappears.
- For admission rejection, check webhook endpoints and logs. If a namespace is demonstrably empty yet blocked, escalate the protected finalize operation to the cluster owner with the inventory and orphan recovery plan.

## Sources

- [Kubernetes finalizer lifecycle](https://kubernetes.io/docs/concepts/overview/working-with-objects/finalizers/)
- [Namespace discovery and finalize procedure](https://cloud.google.com/kubernetes-engine/docs/troubleshooting/terminating-namespaces)
- [StatefulSet force deletion risks](https://kubernetes.io/docs/tasks/run-application/force-delete-stateful-set-pod/)
- [CRD deletion](https://kubernetes.io/docs/tasks/extend-kubernetes/custom-resources/custom-resource-definitions/)
- [kubectl patch options](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_patch/)
- [JSON Patch test and remove, RFC 6902](https://www.rfc-editor.org/rfc/rfc6902.html)
- [API discovery flags](https://kubernetes.io/docs/reference/kubectl/generated/kubectl_api-resources/)
