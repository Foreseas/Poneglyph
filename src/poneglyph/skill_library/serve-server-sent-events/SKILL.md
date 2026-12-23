---
name: serve-server-sent-events
description: "Use this when pushing live updates or LLM token streams from server to browser over SSE (EventSource). Covers event format, ids and Last-Event-ID resume, retry hints, heartbeats, proxy buffering and timeouts, HTTP/1.1 connection limits, auth with cookies, and when to choose WebSockets instead."
metadata:
  version: "1.0.1"
  tags: "server-sent-events, sse, eventsource, streaming, last-event-id, heartbeat, realtime"
  example-task: "Stream progress events to a dashboard; behind nginx events arrive in bursts after a minute and reconnects lose events. Implement SSE properly."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Serve server sent events

## Decision table

| Situation | Do |
| --- | --- |
| One-way server push | SSE |
| Bidirectional or binary | WebSocket |
| Resume after reconnect | send id: per event, read Last-Event-ID header, replay from a buffer |
| Proxy | Content-Type text/event-stream, Cache-Control no-cache, X-Accel-Buffering no |
| Idle connections | comment heartbeat ':\n\n' every 15-30s |

## Commands and code

```text
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache

retry: 3000
id: 42
event: progress
data: {"pct":40}

: heartbeat

```

## Pitfalls

- Browsers allow about 6 HTTP/1.1 connections per origin; many tabs with SSE starve other requests. Use HTTP/2.
- EventSource cannot set custom headers; use cookies or a short-lived token query param that is not logged.
- Compression middleware can buffer events; disable it for the stream.
- Each event ends with a blank line; multi-line data needs one data: line per line.
