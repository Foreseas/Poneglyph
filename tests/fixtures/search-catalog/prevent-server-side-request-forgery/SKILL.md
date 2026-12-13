---
name: prevent-server-side-request-forgery
description: "Stop attacker-controlled URLs from making a server fetch internal addresses or cloud metadata."
metadata:
  version: "1.0.0"
  tags: "ssrf, url-fetch, cloud-metadata, dns-rebinding"
  example-task: "Our link preview fetches any URL a user posts; make sure it cannot reach internal hosts."
---

# Prevent server side request forgery

Resolve the host, pin the address and block private ranges before connecting.
