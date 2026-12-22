---
name: design-zero-downtime-blue-green-deployments
description: "use this when shipping web services or APIs with instant cutover and instant rollback using two parallel production environments (Blue active, Green staging/new): verifying backward-compatible DB/API/cache contracts, warming Green, running smoke/readiness checks, shifting load-balancer traffic cleanly, draining Blue and keeping Blue hot for rapid rollback. Not for single-instance graceful shutdown alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "devops, deployment, blue-green, zero-downtime, reliability, release"
  example-task: "Design a blue-green release workflow on AWS ALB / Nginx for a stateless web API sharing one PostgreSQL database."
---
# Design zero-downtime blue-green deployments

## When to use / not
- Use for implementing low-risk zero-downtime releases with fast load-balancer traffic cutover and instant rollback.
- Not for configuring container SIGTERM draining alone (see design-graceful-shutdown-and-health-checks) or live schema migrations alone (see migrate-live-schemas).

## Steps
1. **Enforce N and N-1 compatibility across shared state**: because Blue and Green briefly coexist (and rollback returns to Blue), database schemas, cache serialization formats, session cookies and queue message payloads MUST remain backward-compatible with BOTH versions simultaneously (expand-contract).
2. **Deploy Green completely idle and verify privately**: provision the new release in Green, verify environment config/secrets, run database expand migrations (if any) and execute automated health + synthetic smoke tests against Green's internal/preview endpoint.
3. **Warm up Green before cutover**: prime JIT/caches/connection pools with synthetic read probes so the first burst of live user traffic does not hit cold latency spikes.
4. **Shift traffic atomically (or via fast weighted ramp)**: switch the load balancer / target group / ingress selector from Blue to Green (or ramp 10 % -> 50 % -> 100 % if canary-verifying) while watching error rate (`5xx`), p95 latency and saturation metrics live.
5. **Drain in-flight connections cleanly on Blue**: keep Blue receiving zero NEW requests while allowing active connections to finish within the load balancer's deregistration delay.
6. **Keep Blue warm for a defined rollback window (15–60 min)**: do NOT destroy Blue immediately; if error rate or business metrics degrade, flip traffic straight back to Blue in seconds rather than rushing a forward hotfix.
7. **Decommission or repurpose Blue only after soak verification**: once Green is stable past the observation window, scale Blue down (or keep as standby) and run any deferred contract-phase DB cleanup in a later release.

## Pitfalls
- Running a destructive DB migration (`DROP COLUMN`, `RENAME TABLE`) during the same deploy, which breaks Blue and makes instant rollback impossible.
- Letting Green and Blue run duplicate singleton cron/scheduled jobs at the same time.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
