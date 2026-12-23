---
name: handle-http-redirects-in-clients
description: "Use this when an HTTP client follows redirects automatically or you implement redirect handling. Covers method changes for 301/302/303 vs 307/308, Authorization and cookie stripping across hosts, redirect limits, https-to-http downgrades, and SSRF via redirects."
metadata:
  version: "1.0.1"
  tags: "http-redirect, 307, 308, authorization-header, ssrf, http-client, follow-redirects"
  example-task: "Our client sends a bearer token, gets a 302 to a CDN on another host, and the token leaks to the CDN logs. Also POSTs turn into GETs after redirects. Fix both."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle http redirects in clients

## Decision table

| Situation | Do |
| --- | --- |
| Need method and body kept | server should use 307/308; clients change POST to GET on 301/302/303 |
| Redirect to another host | drop Authorization, Cookie and custom auth headers (most libraries do, check yours) |
| Fetching user-supplied URLs | disable auto-follow, validate each hop target against SSRF rules, max 5 hops |
| https -> http redirect | refuse |

## Commands and code

```python
r = httpx.get(url, follow_redirects=False)
for _ in range(5):
    if not r.is_redirect: break
    nxt = r.next_request.url
    if nxt.scheme != 'https' or not allowed_host(nxt.host): raise Blocked
    r = client.send(r.next_request)
# requests strips Authorization on host change since 2.x; curl -L keeps custom headers unless --location-trusted is absent
```

## Pitfalls

- curl -L withholds Authorization and Cookie headers from other origins unless --location-trusted, but forwards other custom -H headers (e.g. API-key headers).
- Browser fetch() follows redirects; redirect: 'manual' only yields an opaque-redirect response (status 0, no Location), so inspect redirects from a server-side client.
- An SSRF check on the first URL only is bypassed by a redirect to 169.254.169.254.
- Redirect loops need a hop limit even in custom code.
