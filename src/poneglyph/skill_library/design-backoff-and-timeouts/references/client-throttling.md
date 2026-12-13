# Client-side throttling and retry budgets

Reference for the design-backoff-and-timeouts skill. Sources read 2026-12-12:
gRPC proposal A6 "Client retries" (retryThrottling), AWS SDKs and Tools
reference guide "Retry behavior" (2026 standard mode, opt-in with
`AWS_NEW_RETRIES_2026=true`), IETF draft-ietf-httpapi-ratelimit-headers-12
(20 November 2026, still a draft), RFC 9110 section 10.2.3 (Retry-After).

## Shared token-bucket limiter

```text
# one bucket per dependency, shared by every process (e.g. a Redis script)
rate   = 0.8 * documented_limit_per_second
burst  = small (1 to 5)
acquire():
  loop:
    tokens = min(burst, tokens + (now - last) * rate); last = now
    if paused_until > now: wait(paused_until - now + jitter); continue
    if tokens >= 1: tokens -= 1; return
    wait((1 - tokens) / rate)   # sleep outside the shared store, then re-check
    # each pass re-reads pause and tokens atomically; honor cancellation and the deadline
on 429 with Retry-After T: paused_until = max(paused_until, T)   # all workers
on 429 without header:     rate = rate / 2 for 5 min, then restore stepwise
```

Every attempt, first try or retry, calls `acquire()`. Use the server clock
(Redis TIME) for shared state.

## Retry budget variants

| Variant | Rule | Burst behaviour |
| --- | --- | --- |
| gRPC retryThrottling | token_count starts at maxTokens (example 10); failure -1 (only retryable or non-fatal statuses and negative pushback count, not INVALID_ARGUMENT-style errors); success +tokenRatio (example 0.1); retry or hedge only while token_count > maxTokens/2 | at most about maxTokens/2 failures before retries stop; recovery needs about 1/tokenRatio successes per token |
| AWS SDK standard (2026) | bucket of 500; transient retry costs 14, throttling retry 5; success after retry refunds its cost; success on first try +1 | about 35 transient retries before fail-fast; quota per client instance |
| Rolling ratio | allow a retry only if (retries in the last 60 s + 1) <= 0.1 * first attempts in the last 60 s, checked atomically, plus a floor (e.g. 1 retry per 10 s) | matches the "about 1.1x load" claim directly |

A plain bucket that earns 0.1 per request and holds 10 lets 10 retries out at
once; do not call that "max 10 percent per minute".

## AWS SDK 2026 standard mode numbers

- Max attempts 3 (DynamoDB 4, base 25 ms); `max_attempts = 1` disables retries.
- delay = random(0, 1) * min(20 s, base * 2^retry); base 50 ms transient, 1000 ms throttling.
- `x-amz-retry-after` (milliseconds) is honoured but clamped to [backoff, backoff + 5 s], so at most 25 s.
- Adaptive mode adds a per-client rate limiter that can delay first attempts; AWS recommends it only for a single throttled resource, not as a default.

## Retry-After parsing

```python
from datetime import timezone
from email.utils import parsedate_to_datetime
def retry_after_seconds(value, now):
    if value is None: return None
    v = value.strip()
    if v.isascii() and v.isdigit():
        try: return int(v)
        except ValueError: return None        # absurdly long digit string
    try:
        when = parsedate_to_datetime(v)
        if when.tzinfo is None: when = when.replace(tzinfo=timezone.utc)   # asctime format parses naive
        return max(0, (when - now).total_seconds())
    except (TypeError, ValueError): return None   # ignore garbage, use backoff
```

`now` must be timezone-aware UTC. Add 0 to 10 percent jitter unless the
server already jitters (AWS says its value is pre-jittered).

## Example values for a 1-per-minute poller (estimates)

Connect 3 s, total per attempt 10 s, cycle deadline 45 s, 3 attempts max,
transient backoff base 1 s cap 20 s, limiter at 80 percent of the documented
limit shared by all instances, in-flight 2, interval stretch 1-2-4-8-15 min
on failed cycles, back to normal after 3 good cycles, alert after 10 min
without a good result, stale flag after 2 intervals.
