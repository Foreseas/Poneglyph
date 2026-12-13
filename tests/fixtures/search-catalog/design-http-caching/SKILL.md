---
name: design-http-caching
description: "Make HTTP GET responses cacheable with Cache-Control, ETag and conditional requests."
metadata:
  version: "1.0.0"
  tags: "http-caching, cache-control, etag, conditional-get"
  example-task: "Every GET request for the product page hits the database; let browsers and CDNs cache it."
---

# Design http caching

Send validators and answer conditional requests with 304.
