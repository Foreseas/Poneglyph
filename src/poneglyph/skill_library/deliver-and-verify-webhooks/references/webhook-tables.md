# Webhook tables

Background for the deliver-and-verify-webhooks skill. Values were taken
from the cited documentation on 2026-10-07 and compared again on 2026-12-25;
re-check a provider's docs
before relying on an exact limit.

## Provider signing formats

| Provider | Signed string | Header | Encoding | Replay window | Id for dedupe |
| --- | --- | --- | --- | --- | --- |
| Standard Webhooks 1.0 | `msg_id.timestamp.body` (`v1`); `endpoint_id.msg_id.timestamp.body` (`v2a`) | `webhook-signature: v1,<sig> [v2a,<sig>]` plus `webhook-id`, `webhook-timestamp` | base64; HMAC-SHA256 (`v1`) or Ed25519 over the raw SHA-256 hash (`v2a`); `v1a` is deprecated since November 2026 | library default 5 min, both directions | `webhook-id` (same across retries) |
| Stripe | `t.body` | `Stripe-Signature: t=..,v1=..[,v1=..][,v0=..]` | hex HMAC-SHA256; only `v1` is real, `v0` is a test decoy | library default 5 min; 0 disables | event `id`; also object id + type for split events |
| Slack | `v0:timestamp:body` | `X-Slack-Signature: v0=<hex>`, `X-Slack-Request-Timestamp` | hex HMAC-SHA256 | 5 min in docs example | event id in body |
| GitHub | `body` only | `X-Hub-Signature-256: sha256=<hex>` (SHA-1 `X-Hub-Signature` is legacy) | hex HMAC-SHA256 | none in signature | `X-GitHub-Delivery` (kept on redelivery) |

Test vectors (reproduced locally with Python `hmac`):

- GitHub: secret `It's a Secret to Everybody`, body `Hello, World!`,
  digest `757107ea0eb2509fc211221cce984b8a37570b6d7586c22c46f4379c8b043e17`.
- Slack: secret `8f742231b10e8888abcd99yyyzzz85a5`, timestamp
  `1531420618`, the documented slash-command body, digest
  `a2114d57b48eac39b9ad189dd8316235a7b4a8d21a10bd27519666489c69b503`.

- Standard Webhooks `v2a`: the example in the specification (endpoint
  `ep_2fVZdC8Kx9TR4ZoCqHWt3NnLgRb`) verifies with Node's `crypto.verify` over
  the 32 hash bytes and fails over the unhashed content (2026-12-25).

## Local verification results (2026-10-07)

| Check | Library / runtime | Result |
| --- | --- | --- |
| Re-serialized JSON body | Python 3.13.5 `json.dumps(json.loads(b))` | bytes differ (spaces, `é` to `\u00e9`, `1.10` to `1.1`); HMAC mismatch |
| Delimiter in id | plain concatenation | `msg_x` / `1674087231` / `9.{"a":1}` equals `msg_x.1674087231` / `9` / `{"a":1}` |
| Tolerance edges | standardwebhooks 1.1.0 | 299 s old accepted; 301 s old "too old"; 301 s ahead "too new" |
| Tolerance 0 or None | stripe-python 16.0.0 `WebhookSignature.verify_header` | ten-day-old payload accepted |
| Tolerance 300 | stripe-python 16.0.0 | ten-day-old payload rejected |
| `v0`-only header | stripe-python 16.0.0 | rejected, no `v1` signature |
| Backslash userinfo | CPython `urlsplit("http://example.com\\@evil.com").hostname` | `evil.com` |
| Numeric host forms | glibc `getaddrinfo` | `0x7f.1`, `2130706433`, `0177.0.0.1`, `127.1` all to `127.0.0.1` |
| `100.64.0.1` (CGNAT) | Python `ipaddress` | `is_private` False, `is_global` False |
| `64:ff9b::7f00:1` (NAT64 of 127.0.0.1) | Python `ipaddress` | `is_global` True: block `64:ff9b::/96` explicitly where NAT64 exists |
| `::ffff:127.0.0.1`, `::ffff:169.254.169.254` | Python `ipaddress` | not global |

## Sender response handling (Standard Webhooks, Stripe)

| Response | Meaning for the sender |
| --- | --- |
| 2xx within the timeout | delivered; stop |
| 3xx | failure; do not follow; ask the owner to update the URL |
| 410 Gone | disable the endpoint, stop sending |
| 429, 502, 504 | failure; throttle this endpoint; honour `Retry-After` |
| other 4xx, 5xx, timeout, reset, TLS error | failure; retry on schedule |

Receiver deadlines: GitHub 10 s (GitHub.com), Standard Webhooks suggests a
15 to 30 s sender timeout; Stripe counts timeouts as failures. Stripe
retries live-mode events for up to three days with exponential backoff
(sandbox: three times over a few hours); manual resend works for 15 days
in the dashboard and 30 days with the CLI, and a manual resend does not
cancel scheduled automatic retries.

## Example retry schedule (Standard Webhooks)

| Attempt delay | Time since first attempt |
| --- | --- |
| immediately | 0:00:00 |
| 5 s | 0:00:05 |
| 5 min | 0:05:05 |
| 30 min | 0:35:05 |
| 2 h | 2:35:05 |
| 5 h | 7:35:05 |
| 10 h | 17:35:05 |
| 14 h | 31:35:05 |
| 20 h | 51:35:05 |
| 24 h | 75:35:05 |

Add jitter to each delay. A dedupe store on the receiver must keep ids at
least as long as the full schedule plus manual replay windows.

## Addresses a webhook sender must not reach

Prefer "is global" checks plus explicit blocks; a deny-list alone is
bypass-prone (OWASP).

| Range | Why |
| --- | --- |
| `169.254.169.254`, `fd00:ec2::254`, `metadata.google.internal`, `metadata.amazonaws.com` | cloud metadata credentials |
| `127.0.0.0/8`, `::1/128`, `0.0.0.0/8` | loopback and "this host" |
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | RFC 1918 private |
| `100.64.0.0/10` | carrier-grade NAT, often internal; not "private" in Python |
| `169.254.0.0/16`, `fe80::/10` | link-local |
| `fc00::/7` | IPv6 unique local |
| `::ffff:0:0/96` | IPv4-mapped IPv6; check the embedded IPv4 |
| `64:ff9b::/96`, `64:ff9b:1::/48` | NAT64; the first is reported global by Python 3.13.5 and 3.14.5 |
| `224.0.0.0/4`, `ff00::/8` | multicast |

Connect to the checked address while keeping the hostname for Host, SNI and
certificate verification (curl `--resolve` style), apply the check to
every retry and fallback connection, and disable redirects.

## Sources

- Standard Webhooks specification 1.0.0 (github.com/standard-webhooks).
- Stripe docs, "Receive Stripe events in your webhook endpoint" (signature
  scheme, tolerance, ordering, retries, rotation, raw body).
- GitHub docs, "Validating webhook deliveries" and "Best practices for
  using webhooks" (test vector, 10 s, `X-GitHub-Delivery`).
- Slack docs, "Verifying requests from Slack" (basestring, 5 min, mTLS).
- OWASP Server-Side Request Forgery Prevention Cheat Sheet (rebinding,
  pinning, parser disagreement, deny-list ranges, IMDSv2).
- hookdeck/webhook-skills `webhook-handler-patterns` SKILL.md, used only as
  a counterexample: it stores the event id after processing.
