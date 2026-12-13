# Design rate limits: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when a service must stop one client from consuming capacity meant for
everyone, cap expensive endpoints, slow down brute-force attempts, enforce
paid tiers, or survive overload by dropping the least important work first.
Inputs are the endpoints and their cost, who the callers are and how they
are identified, current traffic per caller (peaks, bursts, batch patterns),
the deployment shape (instances, regions, shared store), and which requests
are critical. Produce, per limit, its purpose, partition key, unit and
algorithm, the numbers and why, where it is enforced, what the client
receives when limited, what happens when the limiter itself fails, and a
rollout and observation plan. If traffic data is missing, mark thresholds as
estimates to be confirmed in shadow mode.

## Knowledge

Limits serve different purposes and should not be merged into one knob.
A per-client limit (fairness, abuse, tiers, brute force) decides by who is
asking. A load shedder decides by the state of the whole system and drops
low-priority work while something is already wrong. Stripe runs four layers:
a request-rate limiter per user (by far the most triggered), a concurrent
requests limiter for CPU-heavy endpoints, a fleet-usage shedder that always
reserves a fraction of capacity (their example is 20%) for critical methods,
and a worker-utilization shedder that sheds test traffic first, then GETs,
then POSTs, before critical methods. Rate limits only fit callers who can
spread their requests out without changing the outcome; they do not create
capacity for genuinely real-time spikes.

Rate and concurrency are different limits. A rate limit counts requests per
time; a concurrency limit counts requests in flight. Slow endpoints are
better protected by a concurrency limit, because a client stuck waiting
tends to retry and pile up more work, and it nudges clients toward "N
workers draining a queue" instead of "hammer and back off on 429". Little's
law links them: in-flight = arrival rate x latency. Static requests-per-second
limits drift out of date as a fleet autoscales; Netflix's concurrency-limits
library instead estimates the limit like a TCP congestion window from
latency (Vegas estimates queueing as `limit x (1 - minRTT / sampleRTT)` and
grows or shrinks the limit by one), and reserves shares of the limit per
traffic class (for example 90% live, 10% batch).

Counting algorithms trade accuracy, burst behaviour, memory and atomicity:

- Fixed window: one counter reset each period. Cheap, but a client can send
  the full quota at the end of one window and again at the start of the next,
  about twice the limit within a moment, and long windows ("5,000 per hour")
  let a buggy script burn the whole quota then lock the user out.
- Sliding log: store every timestamp. Exact, but memory grows with the limit.
- Sliding window counter: keep this and the previous window's counts and
  weight the previous by the share of it still inside the window. Cloudflare
  measured 0.003% wrong decisions over 400 million requests with two numbers
  per key and a single atomic increment.
- Token bucket: a refill rate plus a capacity that sets the allowed burst.
  The usual default for APIs.
- Leaky bucket as a queue: smooths output to a constant rate. A version that
  depends on a background "drip" process misjudges everyone when that
  process lags or dies.
- GCRA: a token bucket stored as one timestamp per key, the theoretical
  arrival time; no drip process and no separate refill bookkeeping. The Go
  library Throttled (in production at Stripe) and the redis-cell module
  implement it.

Token bucket, meter-style leaky bucket and GCRA are the same rate meter with
different storage; pick one and parameterise burst explicitly. A burst
parameter of zero means requests are spaced evenly, so "2 per second" admits
one every 500 ms rather than two at once, and a cost greater than one never
fits. Weighted costs (bytes, rows, tokens, expensive queries) use the same
meters with a quantity per request.

The check-and-update must be atomic. A read, compare and write done as
separate steps lets parallel requests all see the same remaining quota and
all pass. Use one atomic operation (an increment, a server-side script, or a
compare-and-swap loop with a retry cap). Time-based algorithms also need one
clock: with several app servers, take the current time from the shared store
(for example Redis `TIME`) so clock skew does not lock users out or let
them through.

Distributed enforcement is a latency and availability problem. A central
counter on every request adds a round trip and a dependency; per-instance
limits set to global/N drift whenever the load balancer spreads a client
unevenly. Cloudflare counts per point of presence, increments asynchronously,
and once a client crosses the threshold publishes a "mitigate until T" flag
that every server caches locally until T, so an attack stops costing store
queries. Accept approximate global counts where small over-admission is
harmless; keep exact, strongly consistent counting for security limits.

The partition key decides fairness. Prefer the authenticated identity
(API key, tenant, account) over IP; many users share an IP behind NAT or a
corporate proxy, and one attacker rotates IPv6 addresses within a prefix.
Only trust forwarded-for headers set by your own proxies, taking the
client address from the last trusted hop, or anyone can choose their own
key. Unauthenticated endpoints (login, signup, password reset, OTP) need
limits per target account as well as per source, because a distributed
guessing attack uses many sources against one account. Layer short and long
windows (per second for bursts, per day for totals), and decide whether
rejected or failed requests consume quota; if 401 or 403 responses count, a
caller can probe another user's usage.

What the client receives is part of the design. Use 429 Too Many Requests
when a caller exceeded its own quota and 503 Service Unavailable when the
server sheds load, include `Retry-After`, and make the body actionable
(which limit, when to retry). The IETF `RateLimit` and `RateLimit-Policy`
fields (active httpapi draft, -11 in May 2026) describe quota per named
policy as hints, not guarantees; `X-RateLimit-*` headers differ between
vendors in whether reset is seconds, milliseconds or a timestamp. Reset
times shared by many clients (quota renews at midnight) bring every
throttled client back at once; jitter the advertised window.

The limiter must not become the outage. Stripe catches every limiter error
and fails open so a limiter bug or a dead Redis does not reject the API, and
keeps kill switches per limiter. Fail-closed is a deliberate choice for
security counters such as login or OTP attempts, where admitting unlimited
guesses is worse than a brief denial. Reject as early and as cheaply as
possible, before authentication-heavy or database work, or rejected traffic
still costs most of the capacity. Shedding and restoring must both be
gradual, or the system flaps between "shed everything" and "overloaded".

Dark launch every new limit: run it in shadow mode, log who would be
limited, compare with real usage, and talk to the heaviest legitimate users
before enforcing. Keep behaviour identical between test and live modes so
scripts do not break on promotion.

Worked numbers, pseudocode for the sliding window counter, token bucket and
GCRA, a concurrency sizing example and test recipes are in
[algorithm math](algorithm-math.md). Read it when implementing a
limiter or checking that chosen numbers allow the intended burst.

## Method

1. List what needs protecting and why: shared capacity, an expensive
   endpoint, a security-sensitive action, a paid tier, or survival under
   overload. Each purpose becomes its own limit or shedder.
2. Measure current usage per candidate key: typical and peak rate, burst
   size, in-flight count, and the heaviest legitimate callers. Without data,
   start in shadow mode.
3. Choose the partition key per limit (identity first, trusted source address
   only where unauthenticated, per-target for credential endpoints) and the
   unit (requests, cost units, bytes, concurrent requests).
4. Choose the meter: concurrency limit for slow or CPU-heavy endpoints, token
   bucket or GCRA with an explicit burst for request rates, sliding window
   counter where only increments are atomic, layered windows for daily totals.
5. Decide enforcement placement and consistency: edge or gateway for coarse
   abuse, application middleware for identity and cost, exact shared counters
   for security limits, approximate local counting with cached block
   decisions for high-volume traffic. Make every update atomic and use one
   clock.
6. Define the client contract: status code, `Retry-After`, quota headers, an
   actionable body, whether rejected requests count, and documented limits.
7. Define failure behaviour: fail open or closed per limit, timeouts on the
   limiter store, kill switches, and a load shedder with priority classes,
   reserved capacity for critical work, and slow shed and restore.
8. Roll out in shadow mode, review would-be rejections against real users,
   then enforce gradually. Test the boundary burst, parallel requests racing
   for the last unit, clock skew across servers, store outage, and the
   herd at a shared reset time.
9. Observe per limit: allowed versus limited counts, top limited keys,
   limiter latency and error rate, and shedder activations, with alerts when
   a limit suddenly starts rejecting a known good client.

## Boundaries and failure modes

Common failures are a single global limit instead of per-client ones,
fixed windows that admit double bursts, limits keyed on IP for
authenticated APIs or on a spoofable forwarded header, non-atomic
read-then-write counters, per-node clocks, per-instance limits that ignore
uneven balancing, limiters that fail closed by accident when their store is
down, rejection after the expensive work already ran, 429 without
`Retry-After`, reset times that synchronise every client, error responses
that leak another user's quota, shedders that flap, and enforcing new limits
without a shadow period.

How a client should react to 429 or 503 (backoff, jitter, retry budgets,
deadlines) belongs to the backoff and timeout skill. Making a retried write
safe belongs to the idempotency keys skill. Finding which resource
saturates first, and whether capacity rather than a limit is the answer,
belongs to the performance-profiling skill. Races in application state
other than the counter belong to the database race conditions skill.

Completion means every limit has a stated purpose, key, unit, algorithm,
numbers backed by measured or shadow traffic, atomic shared enforcement with
one clock where needed, a documented 429 or 503 contract with `Retry-After`,
explicit fail-open or fail-closed behaviour with a kill switch, a priority
shedder for overload where the service needs one, and tests for boundary
bursts, racing requests, store outage and synchronized resets.
