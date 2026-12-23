# Implement circuit breakers with half-open probes for flaky upstreams: background

## Notes
Circuit breakers protect YOUR service's worker pool from cascading collapse while giving a struggling upstream breathing room to recover.

## Result format
A 3-state circuit breaker with sliding failure window, 5xx/timeout-only failure filter, limited half-open probes, and state metrics.

## Failure cases
- Breaker flaps constantly between Open and Closed: increase minimum sample size, add jitter to `reset_timeout`, and require N consecutive successful probes (e.g. 3) before fully closing.
- Multiple independent downstream endpoints share one global breaker: scope breakers **per dependency (or per critical endpoint)** so one broken PDF-export route does not trip core auth calls.

## Sources (checked 2026-12-23)
- Martin Fowler: Circuit Breaker Pattern (https://martinfowler.com/bliki/CircuitBreaker.html)
- Resilience4j / Polly Circuit Breaker Design Documentation (https://resilience4j.readme.io/docs/circuitbreaker)
