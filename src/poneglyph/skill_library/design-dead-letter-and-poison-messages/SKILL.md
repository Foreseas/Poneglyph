---
name: design-dead-letter-and-poison-messages
description: "Keep queue and stream consumers moving when some messages fail permanently: classify failures, keep a durable retry budget, move exhausted messages atomically to a bounded dead-letter sink with context, choose between unblocking and strict-order halts per partition, and redrive safely. Use for SQS, RabbitMQ, Kafka, Redis Streams or job-queue consumers stuck on a bad message, infinite redelivery loops, or a blind redrive that fired side effects twice. Gives the broker specifics models usually miss: SQS maxReceiveCount and DLQ retention counted from the original enqueue time, RabbitMQ quorum-queue delivery limits versus endless requeue on classic queues, Kafka having no built-in DLQ, Redis Streams XAUTOCLAIM delivery counts, and redrive gates."
metadata:
  version: "1.0.2"
  tags: "dead-letter, dead-letter-queue, DLQ, DLT, poison-message, poison-pill, poison-pill-handling, quarantine-queue, redrive, DLQ-replay, maxReceiveCount, delivery-limit, x-death, durable-attempt-count, bounded-delivery, dead-letter-exchange, DLX, Kafka-DLT, ErrorHandlingDeserializer, SQS-redrive, FIFO-quarantine, message-age-cap, permanent-vs-transient, schema-failure, atomic-dead-letter-move, replay-safety, re-quarantine, sqs-redrive, maxreceivecount, rabbitmq-delivery-limit, kafka-dlq, xautoclaim, redrive"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "One malformed order event keeps failing the consumer; a Kafka partition offset never advances past a bad record, and a blind DLQ redrive republishes the same poison and fires side effects twice. Design durable attempt/age caps, permanent vs transient classification, atomic move to a bounded DLQ/quarantine, Kafka poison-pill offset advance, FIFO quarantine vs halt, and a safe rate-limited redrive with poison gates and completed-key checks."
  resources: "references/dead-letter-poison-tables.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text; SQS, RabbitMQ, Kafka Connect and Redis Streams behaviour from general knowledge of their docs, not re-read in this pass"
  not-checked: "RabbitMQ 4.x default delivery limit value; SQS message-move task limits"
---

# Design dead letter and poison messages

Inputs: broker, ordering needs (FIFO groups, partitions), failure classes
(validation, schema, dependency outage, handler bug), where attempt counts
live, DLQ retention, and whether effects are idempotent. Output:
classification policy, durable budget, atomic dead-letter path, ordering
policy, monitoring, replay checklist.

## Decision rules

- Classify before retrying: permanent failures (unparseable, schema violation, business rejection) go to quarantine on the first attempt; transient ones (timeouts, 5xx, locks) get bounded, spaced retries.
- The budget must survive restarts: use the broker's delivery count or a header, not an in-memory counter.
- SQS: set a redrive policy with `maxReceiveCount` (for example 3 to 5) and a DLQ of the same type (FIFO for FIFO). For standard queues the expiry of a dead-lettered message is still based on its original enqueue time, so give the DLQ a longer retention than the source. Visibility timeout must exceed handler time, or messages are redelivered while still running.
- RabbitMQ: `nack` with requeue on a classic queue loops forever; use a dead-letter exchange and, on quorum queues, a delivery limit (recent versions apply a default; set it explicitly).
- Kafka has no DLQ: the consumer must produce the record to a dead-letter topic with error context, and only then commit the offset (Spring Kafka `DeadLetterPublishingRecoverer`, Kafka Connect `errors.tolerance=all` with `errors.deadletterqueue.topic.name`). A poison record blocks its whole partition until handled.
- Redis Streams: track `XPENDING` delivery counts, reclaim with `XAUTOCLAIM`, move over-budget entries to a dead-letter stream and `XACK` them.
- Ordering: if later messages for the same key depend on the failed one, park the key (hold its subsequent messages) instead of skipping ahead; otherwise quarantine and continue.
- Dead-letter entries carry the original payload, headers, error class and message, attempt count, first and last failure time, consumer version.
- Bound and alert: DLQ depth and age alarms, max size, owners. A silent DLQ is data loss with extra steps.
- Redrive only after the cause is fixed: sample first, run through a poison gate, rely on idempotent handlers, rate-limit the redrive, and send repeat failures back to quarantine, not into a loop.

## Method

1. List failure classes and map each to quarantine or retry; set budgets.
2. Configure the broker path (redrive policy, DLX, DLT producer, stream reclaim) using [dead letter tables](references/dead-letter-poison-tables.md).
3. Decide per stream whether order requires parking keys.
4. Add metrics and alarms; write the replay runbook.
5. Test: a malformed message is quarantined once and others flow; a dependency outage retries then recovers without dead-lettering everything; redrive twice causes no duplicate effects.

Background: [background](references/background.md).

## Boundaries

Client-side retry timing: backoff and timeouts skill. Duplicate effects:
idempotency keys skill. Publishing side: transactional outbox skill. Done
when a poison message cannot stall healthy work and redrive is safe.
