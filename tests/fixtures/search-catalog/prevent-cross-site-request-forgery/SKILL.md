---
name: prevent-cross-site-request-forgery
description: "Stop other sites from sending forged state-changing HTTP requests with the user's cookies."
metadata:
  version: "1.0.0"
  tags: "csrf, request-forgery, samesite, cookies"
  example-task: "A malicious page can submit a transfer request to our bank app."
---

# Prevent cross site request forgery

Require a token on every unsafe HTTP request and set SameSite cookies.
