---
name: design-aws-lambda-functions
description: "Use this when building or debugging AWS Lambda functions. Covers cold starts and init code, timeouts relative to event sources (SQS visibility timeout, API Gateway 29s), concurrency limits and reserved concurrency, connection reuse and RDS Proxy, idempotency for retries, partial batch failures, and memory/CPU coupling."
metadata:
  version: "1.0.1"
  tags: "aws-lambda, serverless, cold-start, sqs-trigger, reserved-concurrency, rds-proxy, partial-batch-response"
  example-task: "Our SQS-triggered Lambda processes messages twice, sometimes exhausts database connections, and times out behind API Gateway. Fix the design."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Design aws lambda functions

## Decision table

| Situation | Do |
| --- | --- |
| SQS trigger | visibility timeout at least 6x function timeout; ReportBatchItemFailures so one bad message does not retry the whole batch |
| Database connections | create clients outside the handler, cap with reserved concurrency, use RDS Proxy |
| Synchronous API behind API Gateway | default 29s integration timeout (Regional/private REST APIs can request more); longer work goes async |
| Slow cold starts | smaller packages, init outside handler, SnapStart (Java/Python/.NET) or provisioned concurrency |

## Commands and code

```python
db = connect()  # init once per execution environment
def handler(event, context):
    failures = []
    for rec in event['Records']:
        try: process(rec)  # must be idempotent
        except Exception: failures.append({'itemIdentifier': rec['messageId']})  # FIFO: stop here, report this and the rest
    return {'batchItemFailures': failures}
```

## Pitfalls

- Lambda retries async invocations twice and SQS redelivers; every handler must be idempotent.
- Memory setting also scales CPU; a 128 MB function can be slower and costlier than 1024 MB.
- Unbounded concurrency can take down downstream databases; reserved concurrency is also a cap.
- Code after returning the response does not reliably run; finish work before returning.
