---
name: design-backoff-and-timeouts
description: "Design timeouts, retries and exponential backoff with jitter for remote calls."
metadata:
  version: "1.0.0"
  tags: "timeouts, backoff, retries, jitter"
  example-task: "Calls to the payment service hang; add timeouts and retries."
---

# Design backoff and timeouts

Set a deadline per call and retry only idempotent requests.
