# Route traffic with Kubernetes Ingress or Gateway API: result format and failure cases

## Result format

Return class, address, listener, certificate SAN and backend. Match status `observedGeneration` to generation, check Gateway `Programmed` and route parent `Accepted` and `ResolvedRefs`. Verify backend identity for `/api` and `/api/x` and exclusion of `/apix`.

## Failure cases

- For a default certificate or edge 404, inspect SNI, listener hostname intersection, class and path precedence. For an application 404, inspect the path received by the backend.
- For 502/503, check ready endpoints, Service selectors, network policy and HTTP versus HTTPS to the backend. Server-side dry run alone cannot prove routing.

## Sources

- [Ingress v1 path and TLS rules](https://kubernetes.io/docs/concepts/services-networking/ingress/)
- [Gateway API HTTP routing](https://gateway-api.sigs.k8s.io/guides/user-guides/http-routing/)
- [Listener TLS configuration](https://gateway-api.sigs.k8s.io/guides/user-guides/tls/)
- [Cross-namespace permissions](https://gateway-api.sigs.k8s.io/reference/api-types/referencegrant/)
- [Gateway status conditions](https://gateway-api.sigs.k8s.io/docs/concepts/troubleshooting/)
- [Cross-namespace route attachment](https://gateway-api.sigs.k8s.io/guides/user-guides/multiple-ns/)
- [EndpointSlice readiness](https://kubernetes.io/docs/concepts/services-networking/endpoint-slices/)
