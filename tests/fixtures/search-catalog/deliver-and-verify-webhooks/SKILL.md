---
name: deliver-and-verify-webhooks
description: "Send and verify webhooks with signatures, retries, at-least-once delivery and SSRF protection for customer URLs."
metadata:
  version: "1.0.0"
  tags: "webhook, webhooks, signature, retries, ssrf, at-least-once"
  example-task: "Customers register webhook URLs; deliveries are retried, and a URL that points at an internal host is an SSRF risk."
---

# Deliver and verify webhooks

Sign every delivery, retry with backoff and treat customer URLs as SSRF input.
