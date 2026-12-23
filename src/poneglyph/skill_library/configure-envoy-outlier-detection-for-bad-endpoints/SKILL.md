---
name: configure-envoy-outlier-detection-for-bad-endpoints
description: "use this when one unhealthy backend pod in an Envoy cluster passes `/healthz` probes yet returns 5xx errors or timeouts on real traffic ('gray failure'), and you want Envoy passive `outlier_detection` to eject the bad endpoint automatically with a safe `max_ejection_percent` cap. Not a replacement for active health checks."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "devops, envoy, resilience, load-balancing, service-mesh"
  example-task: "Configure Envoy `outlier_detection` with `consecutive_5xx: 5`, `base_ejection_time: 30s`, and `max_ejection_percent: 30` so gray-failing pods are isolated without cascading collapse."
---
# Configure Envoy outlier detection for bad endpoints

## When to use / not
- Use on Envoy clusters (standalone or Istio/service mesh) alongside active health checks to isolate single degraded hosts experiencing disk stalls, bad caches, or local DB socket errors.
- Never set `max_ejection_percent: 100` without panic threshold safeguards—if a downstream DB outage makes ALL pods return 500s, ejecting 100 % of endpoints causes total blackout and prevents recovery.

## Steps
1. **Configure `outlier_detection` on the Envoy `Cluster` definition:** start conservatively with `consecutive_5xx: 5` (or for 502/503/504 gateway errors set `consecutive_gateway_failure: 3` AND explicitly raise `enforcing_consecutive_gateway_failure` above its default `0`), `interval: 10s`, and `base_ejection_time: 30s`.
2. **Cap blast radius strictly with `max_ejection_percent` (typically 10–30 %):** keep `max_ejection_percent` well below 50 % (default is 10 %; e.g., 20–30 % on larger pools) so a global dependency outage never ejects the entire healthy backend pool.
3. **Enable `split_external_local_origin_errors: true` when distinguishing network vs app 5xx:** this separates locally originated timeouts/resets (`consecutive_local_origin_failure`) while keeping external 5xx tracking active—explicitly tune `enforcing_consecutive_5xx` (e.g., `0` if you want to prevent client-triggered HTTP 500s from ejecting hosts).
4. **Pair with `enforcing_consecutive_5xx: 100` (or start at `0` for shadow dry-run):** roll out in observation mode (`enforcing_*: 0`) first in production to inspect ejection metrics before enforcing live traffic shifts.
5. **Monitor Envoy outlier stats and verify automatic re-entry:** track `cluster.<name>.outlier_detection.ejections_active`, `ejections_enforced_total`, and `ejections_overflow`—ejected hosts re-enter after `base_ejection_time * ejection_count` (linear backoff capped by `max_ejection_time`), or earlier if active health checks pass and `always_eject_one_host` / health-check re-entry permits.

## Pitfalls
- Setting `max_ejection_percent: 100` so a transient shared-database blip ejects every single backend pod simultaneously.
- Using `consecutive_5xx` on an API where a single bad client request triggers 500s across healthy pods, causing healthy endpoints to be ejected.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
