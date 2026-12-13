---
name: route-traffic-with-kubernetes-ingress
description: "use this when an HTTP service needs public routing, TLS termination or a fix for a default certificate, 404 or 503. Check IngressClass, Gateway listeners, HTTPRoute attachment, path rules and EndpointSlices."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "kubernetes-ingress, gateway-api, http-routing, tls-termination, services"
  example-task: "Serve /api over HTTPS but keep /apix out of the route and check the certificate before DNS cutover."
---

# Route traffic with Kubernetes Ingress or Gateway API

## When to use

Use for HTTP(S) host and path routing. Use a transport-specific listener or Service for raw TCP or UDP. Identify the external hostname, edge IP, class, Service port and backend protocol.

## Prerequisites

Use kubectl, an installed matching controller and a ready Service. Examples assume namespace `web`, Service `api` on port 80, DNS name `api.example.test` and TLS Secret `api-tls` with a matching key and leaf-first chain.

## Decision table

| Situation | Action |
| --- | --- |
| Existing Ingress controller | Use stable `networking.k8s.io/v1` (Kubernetes 1.19+) with explicit `ingressClassName`. The Ingress API is frozen. |
| Shared gateway with delegated routes | Use installed Gateway API v1 resources and an accepted GatewayClass. Match a listener with `parentRefs.sectionName`. |
| Exact path versus subtree | Ingress `Exact` matches case and trailing slash. `Prefix` uses path elements. Longest match wins, then Exact on a tie. |

## Steps / commands

1. Inspect `kubectl get ingressclass`, `kubectl api-resources --api-group=gateway.networking.k8s.io`, `kubectl -n web get svc api -o yaml` and `kubectl -n web get endpointslice -l kubernetes.io/service-name=api -o yaml`. Confirm ready addresses, target ports and the app's expected path.
2. Choose one manifest. For Ingress, substitute a real class. The TLS Secret belongs in the Ingress namespace. Match the rule host to the certificate SAN.

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata: {name: api, namespace: web}
spec:
  ingressClassName: edge
  tls: [{hosts: [api.example.test], secretName: api-tls}]
  rules:
    - host: api.example.test
      http:
        paths:
          - {path: /api, pathType: Prefix, backend: {service: {name: api, port: {number: 80}}}}
```

3. For Gateway API, use an existing `web/edge` Gateway with HTTPS listener `https` on 443, `tls.mode: Terminate` and `certificateRefs` pointing to `api-tls`. Attach the following route to that listener.

```yaml
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: {name: api, namespace: web}
spec:
  parentRefs: [{name: edge, sectionName: https}]
  hostnames: [api.example.test]
  rules:
    - matches: [{path: {type: PathPrefix, value: /api}}]
      backendRefs: [{name: api, port: 80}]
```

4. Save the selected document as `route.yaml`. Run `kubectl apply --dry-run=server -f route.yaml`, then `kubectl apply -f route.yaml`. Check `kubectl -n web describe ingress api` or `kubectl -n web get gateway/edge httproute/api -o yaml` and events.
5. Probe with `curl -i --resolve "api.example.test:443:$ip" https://api.example.test/api/health`. This preserves both Host and TLS SNI. Use the actual issuer bundle for private trust.

## Pitfalls

- `port` references the Service port. Prefix routing preserves the prefix unless a supported rewrite is configured. TLS termination leaves a separate backend transport decision.
- Cross-namespace route attachment needs listener `allowedRoutes` consent. A cross-namespace backend or certificate reference needs a ReferenceGrant in the referenced namespace.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
