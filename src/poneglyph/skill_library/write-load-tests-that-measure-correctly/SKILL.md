---
name: write-load-tests-that-measure-correctly
description: "Use this when running load or performance tests with k6, Gatling, Locust, JMeter or wrk. Covers open vs closed workload models, coordinated omission, realistic think times and data, percentiles instead of averages, warmup, test environment parity, and thresholds as pass/fail criteria."
metadata:
  version: "1.0.1"
  tags: "load-testing, k6, coordinated-omission, open-model, percentiles, gatling, performance-testing"
  example-task: "Our load test with 100 virtual users shows p99 of 200ms, but production at the same request rate has multi-second p99. Fix the load test."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Write load tests that measure correctly

## Decision table

| Situation | Do |
| --- | --- |
| Target a request rate (like production traffic) | open model: k6 constant-arrival-rate, Gatling constantUsersPerSec |
| Measure tail latency | record p95/p99/max, use tools that correct coordinated omission (wrk2, arrival-rate executors) |
| Realistic behaviour | varied data (no single cached id), think time, mix of endpoints |
| Pass/fail | thresholds in the script (k6 thresholds) and run in CI against a stable env |

## Commands and code

```javascript
export const options = {
  scenarios: { api: { executor: 'constant-arrival-rate', rate: 500, timeUnit: '1s', duration: '10m', preAllocatedVUs: 200, maxVUs: 1000 } },
  thresholds: { http_req_duration: ['p(99)<800'], http_req_failed: ['rate<0.01'], dropped_iterations: ['count==0'] },
};
export default function () { http.get(`${BASE}/items/${randomId()}`); }
```

## Pitfalls

- Closed models (fixed VUs) slow their request rate when the server slows, hiding latency (coordinated omission).
- A load generator at 100% CPU measures itself; watch generator resources.
- Testing against a tiny dataset makes caches hit 100% and the database look fast.
- Averages hide tail latency; report percentiles and the error rate together.
