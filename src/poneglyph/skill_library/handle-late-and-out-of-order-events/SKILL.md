---
name: handle-late-and-out-of-order-events
description: "Use this when stream processing (Flink, Spark Structured Streaming, Kafka Streams, Beam) or batch aggregations must handle events that arrive late or out of order. Covers event time vs processing time, watermarks, allowed lateness, window types, late-data side outputs, and state size."
metadata:
  version: "1.0.2"
  tags: "stream-processing, watermarks, event-time, late-data, windowing, flink, spark-streaming"
  example-task: "Mobile events arrive up to 2 hours late; our hourly counts computed on arrival time are wrong. Redesign with event time and watermarks."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle late and out of order events

## Decision table

| Situation | Do |
| --- | --- |
| Aggregations by when things happened | event-time windows, not processing time |
| Bounded lateness known | watermark = max event time - allowed delay (e.g. 2h) |
| Data later than watermark | side output to a correction path or reprocess batch |
| State growth | watermarks let the engine drop old window state; without them state grows forever |

## Commands and code

```python
(events.withWatermark('event_time', '2 hours')
   .groupBy(window('event_time', '1 hour'), 'country')
   .count()
   .writeStream.outputMode('update').option('checkpointLocation', ckpt).start())
# Flink (Java): WatermarkStrategy.<E>forBoundedOutOfOrderness(Duration.ofHours(2)).withTimestampAssigner(...)
```

## Pitfalls

- Device clocks are wrong; clamp or reject event times far in the future.
- One idle partition holds back the global watermark; configure idleness (Flink withIdleness).
- Append output mode emits a window only after the watermark passes; dashboards look delayed by the lateness bound.
- Larger lateness = more state and memory; pick from measured delay percentiles.
