# Configure Envoy outlier detection for bad endpoints: background

## Notes
Envoy's passive outlier detection complements active `/healthz` checks: active checks remove dead pods before traffic hits them, while outlier detection catches live request-path gray failures.

## Result format
A blast-radius-capped Envoy `outlier_detection` cluster configuration isolating gray-failing endpoints with verified ejection telemetry.

## Failure cases
- Healthy pods get ejected during a downstream DB outage: lower `max_ejection_percent` (e.g., 10–20 %) and rely on `consecutive_gateway_failure` / `consecutive_local_origin_failure` instead of app-level 500s.
- Bad pod stays ejected for too long after recovery: cap linear ejection backoff (`base_ejection_time * ejection_count`) by setting `max_ejection_time: 120s`.

## Sources (checked 2026-12-23)
- Envoy Proxy Official Documentation: Outlier Detection Architecture & Configuration (https://www.envoyproxy.io/docs/envoy/latest/intro/arch_overview/upstream/outlier)
- Envoy Proxy API Reference: cluster.v3.OutlierDetection Proto (https://www.envoyproxy.io/docs/envoy/latest/api-v3/config/cluster/v3/outlier_detection.proto)
