---
name: handle-client-ip-behind-proxies
description: "Use this when code reads the client IP for rate limiting, audit logs, geo or allow-lists behind load balancers, CDNs or reverse proxies. Covers X-Forwarded-For parsing from the right with trusted hop counts, the Forwarded header, framework trust-proxy settings, and spoofing via client-sent headers."
metadata:
  version: "1.0.1"
  tags: "client-ip, x-forwarded-for, reverse-proxy, trust-proxy, rate-limit, spoofing, forwarded-header"
  example-task: "Rate limiting uses the first X-Forwarded-For value; attackers rotate fake IPs in that header. Behind it is an AWS ALB. Fix the IP detection."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle client ip behind proxies

## Decision table

| Situation | Do |
| --- | --- |
| Fixed proxy chain (e.g. one ALB) | take the Nth address from the right where N = trusted hops; ignore the rest |
| CDN in front | use the CDN's own header (CF-Connecting-IP, True-Client-IP) only if the origin accepts traffic solely from the CDN |
| Framework setting | Express app.set('trust proxy', 1); ASP.NET ForwardedHeadersOptions with KnownProxies; Django no built-in, use middleware |
| Directly exposed app | ignore forwarding headers entirely, use the socket address |

## Commands and code

```python
def client_ip(remote_addr, xff, trusted_hops=1):
    chain = [p.strip() for p in xff.split(',') if p.strip()] if xff else []
    chain.append(remote_addr)
    # rightmost entries are added by our proxies; skip them
    idx = len(chain) - 1 - trusted_hops
    return chain[idx] if idx >= 0 else None  # fewer hops than trusted proxies: reject, never trust chain[0]
```

## Pitfalls

- The leftmost X-Forwarded-For value is client-controlled; never trust it for security decisions.
- trust proxy = true in Express trusts every hop, so spoofing works again; use a hop count or subnet list.
- IPv6 and IPv4-mapped addresses (::ffff:1.2.3.4) need normalizing before comparing or rate limiting; rate-limit IPv6 by /64.
- If the app is also reachable without the proxy, header trust is a bypass; restrict ingress at the network level.
