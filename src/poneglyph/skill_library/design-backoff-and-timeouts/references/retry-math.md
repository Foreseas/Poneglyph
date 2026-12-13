# Retry math and worked example

## Backoff formulas

Let `base` be the first wait, `cap` the maximum wait, and `attempt` start at 0.

- Capped exponential, no jitter: `min(cap, base * 2^attempt)`. Avoid; clients
  that failed together retry together.
- Full jitter: `random(0, min(cap, base * 2^attempt))`. Least total work; good
  default.
- Equal jitter: `half = min(cap, base * 2^attempt) / 2`, wait
  `half + random(0, half)`. Keeps a minimum wait but does more work and takes
  longer than full jitter.
- Decorrelated jitter: `wait = min(cap, random(base, previous_wait * 3))`.
  Similar completion time to full jitter with somewhat more calls.

For scheduled work across many hosts, derive the offset from a stable value
such as a hash of the host name, so the spread is repeatable and easier to
debug than a fresh random number each run.

## Load amplification

| Policy during a full outage | Load on dependency |
| --- | --- |
| No retries | 1x |
| 3 attempts at one layer | up to 3x |
| 3 attempts at each of 5 layers | up to 3^5 = 243x |
| 3 attempts plus a 10% retry budget per client | about 1.1x over the budget window (a rolling-ratio budget; a plain bucket allows a burst first, see client throttling) |

## Deadline check before each retry

```text
remaining = deadline - now
if remaining < next_wait + expected_call_time: stop and return the error
else: sleep next_wait, then recompute remaining (after sleeping and after any limiter or concurrency wait) and call with timeout = min(per_call_timeout, remaining); every wait honors cancellation
```

## Worked example

A checkout service calls a payments API through an internal gateway. The
gateway, the checkout service, and the web frontend each retried three times
immediately, so one payment outage produced up to 27 calls per user click.

1. Payments `charge` gets an idempotency key; read calls are already safe.
2. Only the gateway retries payments: 3 attempts, full jitter with base
   100 ms and cap 1 s, honouring Retry-After on 429 and 503.
3. Checkout and the frontend stop retrying and pass a "payments unavailable,
   do not retry" error up to the user interface.
4. The frontend sets a 4 s deadline and passes remaining time down; the
   gateway skips a retry when less than the next wait plus about 300 ms is
   left.
5. A per-gateway retry budget of 10% caps outage load near 1.1x, and the
   retry ratio is graphed per dependency.

Test: inject 100% 503 from payments and check calls per click stay at 3 or
fewer and fall toward 1.1x across the fleet; inject 2 s latency and check
requests fail by the 4 s deadline instead of hanging.
