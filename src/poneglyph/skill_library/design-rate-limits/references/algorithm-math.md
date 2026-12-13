# Algorithm math and test recipes

Numbers below are worked examples to check a design, not recommended limits.

## Fixed window boundary burst

Limit 100 per minute, counter reset on the minute. A client sends 100
requests at 12:00:59.9 and 100 more at 12:01:00.0. Both windows are within
their quota, yet the server received 200 requests in 0.1 s. Any fixed window
admits up to twice the limit around a boundary. Long windows add a second
problem: a script that sends the whole hourly quota in its first minute is
then locked out for 59 minutes, and the server must still absorb that burst
once per window.

## Sliding window counter

Keep `prev` (count in the previous window) and `curr` (count so far in the
current window). With window length `W` and `elapsed` time into the current
window:

```text
estimate = prev * (W - elapsed) / W + curr
allow if estimate + cost <= limit, then curr += cost
```

Cloudflare's example: limit 50 per minute, 42 requests in the previous
minute, 18 in the current one, 15 s into it.

```text
estimate = 42 * (60 - 15) / 60 + 18 = 31.5 + 18 = 49.5
```

One more request in the next second is over the limit. The estimate assumes
the previous window's requests were spread evenly. Storage is two integers
per key, and the update is one atomic increment of `curr` keyed by window
start; read both keys in one call. Cloudflare measured 0.003% wrong
decisions over 400 million requests from 270,000 sources, an average 6%
difference between estimated and real rate, and no false positives.

## Token bucket

State per key: `tokens` and `last` (time of last update). Parameters: refill
`rate` (tokens per second) and `capacity` (largest burst).

```text
now      = store_time()
tokens   = min(capacity, tokens + (now - last) * rate)
last     = now
if tokens >= cost: tokens -= cost; allow
else:              retry_after = (cost - tokens) / rate; deny
```

All of this must run as one atomic step in the shared store (a server-side
script or a transaction), otherwise parallel requests read the same
`tokens` and all pass. Set a key expiry of about `capacity / rate` so idle
keys disappear; an absent key means a full bucket.

## GCRA (generic cell rate algorithm)

One stored value per key, the theoretical arrival time `tat`. Parameters
follow the Throttled library:

```text
T   = period / rate                 # emission interval
tau = T * (burst + 1)               # delay variation tolerance

now     = store_time()
tat     = stored_tat or now
new_tat = max(tat, now) + cost * T
allow_at = new_tat - tau
if now < allow_at:
    deny, retry_after = allow_at - now        # stored value unchanged
else:
    store new_tat with expiry (new_tat - now)  # compare-and-swap or script
    remaining = floor((tau - (new_tat - now)) / T)
```

Example: 10 per second with burst 4. `T = 100 ms`, `tau = 500 ms`, so five
requests fit at once. A fresh key admits the first request with
`new_tat = now + 100 ms` and `remaining = 4`. After five instant requests
`tat = now + 500 ms`; a sixth gives `allow_at = now + 100 ms` and is denied
with `retry_after = 100 ms`. Because the denial does not move `tat`,
hammering while limited does not extend the lockout. With `burst = 0`, a
request costing more than one unit can never be admitted.

Throttled stores with set-if-not-exists for new keys and compare-and-swap
for existing ones, retrying a bounded number of times (10 by default) and
returning an error rather than looping forever under contention.

## Concurrency limits

Little's law: average in-flight requests = arrival rate x average latency.
Example: 200 requests per second at 150 ms average is about 30 in flight.
A limit set near the normal peak in-flight count (for example 40 here)
rejects work only when latency or arrivals rise, which is exactly when
queueing starts. Track the in-flight gauge in a `finally` path so errors
and timeouts always release their slot, and give every slot a timeout so a
crashed handler cannot leak it.

Adaptive limits treat the limit like a congestion window. Netflix's Vegas
limiter estimates the queue as `limit x (1 - minRTT / sampleRTT)`; at the end
of each sampling window it grows the limit by one when the queue is below
alpha (typically 2 to 3) and shrinks it by one above beta (typically 4 to 6).
Their README recommends a delay-based limiter on servers and a loss-based
one (AIMD) or a combined one on clients. Partitioned limits give classes a
guaranteed share, for example live 90% and batch 10%, with unclassified
traffic using only spare capacity.

## Priority load shedding

Classify every request before expensive work. Stripe's worker-utilization
shedder uses four classes, shed in this order: test mode traffic, GETs,
POSTs, critical methods. Shed one class, wait, and only escalate if
utilization stays high; restore in the reverse order just as slowly. Their
fleet-usage shedder counts in-flight requests by class in a shared store
and rejects non-critical requests above their allocation (80% when 20% is
reserved) with 503.

## Test recipes

- Boundary burst: send the full quota just before a window boundary and
  again just after; a fixed window admits both, a sliding counter or token
  bucket should not.
- Racing for the last unit: set remaining quota to 1, fire 50 parallel
  requests, assert exactly one is admitted. Repeat many times; a non-atomic
  read-then-write passes occasionally and fails under load.
- Clock skew: run two app servers with clocks offset by several seconds
  against the same store; limits must behave as with synchronized clocks,
  which only holds when time comes from the store.
- Store outage: stop the shared store or inject timeouts; request limits
  should fail open within the limiter timeout, security limits should fail
  closed, and the error rate of the API must not jump.
- Shared reset: give many throttled clients the same reset time and check
  that the advertised windows are jittered and the returning load is spread.
- Shadow mode: log decisions without enforcing for at least one full
  business cycle (including batch jobs and month-end) and review the top
  would-be-limited keys before turning enforcement on.
