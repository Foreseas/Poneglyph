---
name: inject-faults-to-test-resilience
description: "Use this when you need to prove timeouts, retries, circuit breakers and fallbacks work before production does it for you. Covers Toxiproxy for latency, resets and bandwidth limits in tests, chaos experiments in staging, killing pods, DNS failures, and asserting on behaviour rather than absence of errors."
metadata:
  version: "1.0.0"
  tags: "fault-injection, chaos-engineering, toxiproxy, resilience-testing, timeouts, retries, failure-testing"
  example-task: "We added timeouts and a circuit breaker for the payment client but never tested them. Write automated tests that inject latency and connection resets."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Inject faults to test resilience

## Decision table

| Situation | Do |
| --- | --- |
| Integration tests | Toxiproxy between app and dependency; add latency, timeout, reset_peer toxics |
| Kubernetes staging | chaos tools (Chaos Mesh, Litmus) for pod kill and network delay |
| Unit level | fake client that raises timeouts and errors on schedule |
| Assert | user-visible outcome (fallback, error code, duration bound), plus breaker state metrics |

## Commands and code

```bash
toxiproxy-cli create -l 0.0.0.0:26379 -u redis:6379 redis
toxiproxy-cli toxic add -t latency -a latency=3000 redis
toxiproxy-cli toxic add -t reset_peer -a timeout=500 redis
toxiproxy-cli toxic remove -n latency_downstream redis
```

## Pitfalls

- Only testing total outage misses the hard case: slow responses that hold connections.
- Assert maximum duration of the request under fault; a passing test that takes 30s means the timeout did not apply.
- Run chaos in production only with blast-radius limits and an abort switch.
- Restore toxics in teardown or later tests inherit the fault.
