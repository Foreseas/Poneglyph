---
name: design-rate-limits
description: "Protect an API from clients that send too many requests with per-client rate limits and token buckets."
metadata:
  version: "1.0.0"
  tags: "rate-limiting, throttling, quota, token-bucket"
  example-task: "One client floods our public API; add rate limits per client."
---

# Design rate limits

Count requests per client key in an atomic store and answer 429 with Retry-After.
