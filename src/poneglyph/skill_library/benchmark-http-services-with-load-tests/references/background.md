# Benchmark HTTP services with load tests: background

## Notes
Coordinated omission is the #1 benchmark fallacy: if your load generator waits for slow responses before sending the next request, it systematically under-reports tail latency right when the server struggles most.

## Result format
Load-test plan + k6/wrk2 script template (warm-up, constant-arrival-rate stages, SLO thresholds), generator sanity checks and telemetry correlation sheet.

## Failure cases
- Load generator hits `EADDRNOTAVAIL` (ephemeral port exhaustion): enable HTTP keep-alive connection reuse, raise local ephemeral port range or distribute load across multiple generator nodes.
- Latency spikes periodically every 60 seconds during soak test: cross-check timestamps against background cron jobs, log rotation, cache expiry thundering herds or DB checkpoints.

## Sources (checked 2026-12-20)
- Grafana k6 Documentation, Open vs Closed Models & Thresholds (grafana.com/docs/k6)
- Gil Tene / Brendan Gregg, Systems Performance & Coordinated Omission Overview (brendangregg.com)
- Primary guidance reference: https://grafana.com/docs/k6/latest/testing-guides/running-large-tests/
