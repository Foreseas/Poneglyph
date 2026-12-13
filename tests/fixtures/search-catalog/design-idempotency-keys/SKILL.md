---
name: design-idempotency-keys
description: "Make retried requests and redelivered messages safe so that a state change happens exactly once."
metadata:
  version: "1.0.0"
  tags: "idempotency, exactly-once, retries, deduplication"
  example-task: "A timed-out create-order request is retried and creates duplicate orders."
---

# Design idempotency keys

Store an idempotency key with the result and return the stored result on a retry.
