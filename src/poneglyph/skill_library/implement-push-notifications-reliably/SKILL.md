---
name: implement-push-notifications-reliably
description: "Use this when sending push notifications to iOS and Android via APNs and FCM. Covers token lifecycle and cleanup, data vs notification messages, priority and collapse keys, Android 13 runtime permission, notification channels, silent push limits, and handling taps for deep links."
metadata:
  version: "1.0.1"
  tags: "push-notifications, fcm, apns, device-tokens, notification-channels, mobile, deep-links"
  example-task: "Our push delivery rate is low, users get duplicate notifications, and Android 13 users never see them. Fix the push setup."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 19/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Implement push notifications reliably

## Decision table

| Situation | Do |
| --- | --- |
| Token management | store per device with last seen; delete on FCM UNREGISTERED/APNs 410 |
| Android 13+ | request POST_NOTIFICATIONS at a meaningful moment; create channels with importance |
| Replace outdated notifications | collapse_key (FCM) / apns-collapse-id |
| Silent/background updates | data-only with content-available; limited and not guaranteed, do not rely on them |

## Commands and code

```json
{"message": {
  "token": "<fcm-token>",
  "notification": {"title": "Order shipped", "body": "Arrives Friday"},
  "data": {"deeplink": "app://orders/123"},
  "android": {"collapse_key": "order-123", "notification": {"channel_id": "orders", "tag": "order-123"}},
  "apns": {"headers": {"apns-collapse-id": "order-123", "apns-priority": "10"}}
}}
```

## Pitfalls

- The legacy FCM HTTP API was shut down in 2024; use HTTP v1 with OAuth service account credentials.
- Sending to stale tokens hurts delivery metrics and costs; prune them.
- High priority for non-urgent messages gets your app's priority lowered by Android.
- Notification payloads are visible to the push providers; avoid sensitive content or use encrypted data payloads.
