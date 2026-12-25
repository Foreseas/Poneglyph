---
name: deliver-and-verify-webhooks
description: Send and receive webhooks so a forged, replayed, duplicated, reordered or slow webhook call cannot cause a wrong action and a sender cannot be turned against its own network, by signing webhook id, timestamp and raw body with a per-endpoint secret (HMAC-SHA256 or Ed25519, Standard Webhooks style), verifying the exact received bytes in constant time with a bounded timestamp tolerance and rotation-safe multiple signatures, deduplicating on the event id with an atomic insert, treating order as unknown and re-reading current state, acknowledging fast and processing from a queue, retrying with jittered backoff over days and disabling dead endpoints, and guarding user-supplied URLs against SSRF with resolve-then-pin, no redirects and an egress proxy; proven with vendor test vectors, re-serialization, replay, delimiter, clock-skew and private-address tests.
metadata:
  version: "1.0.1"
  tags: "webhook, webhooks, web-hook, http-callback, callback-url, webhook-receiver, webhook-consumer, webhook-handler, webhook-endpoint, webhook-sender, webhook-producer, send-webhooks, receive-webhooks, verify-webhook, webhook-signature, signature-verification, signing-secret, webhook-secret, whsec, hmac, hmac-sha256, ed25519, asymmetric-signature, standard-webhooks, webhook-id, webhook-timestamp, webhook-signature-header, stripe-signature, stripe-webhooks, x-hub-signature-256, github-webhooks, x-github-delivery, x-slack-signature, slack-signing-secret, slack-events-api, raw-body, raw-request-body, body-parser, json-reserialization, constant-time-compare, timing-attack, timingsafeequal, compare-digest, replay-attack, replay-protection, timestamp-tolerance, clock-skew, thin-payload, full-payload, snapshot-event, fetch-latest-state, webhook-queue, disable-endpoint, 410-gone, secret-rotation, roll-secret, ip-allowlist, mutual-tls, mtls, csrf-exempt, ssrf, server-side-request-forgery, dns-rebinding, ip-pinning, metadata-endpoint, 169-254-169-254, imds, private-ip, nat64, cgnat, url-parser-confusion, redirects, egress-proxy, smokescreen, payment-webhook, stripe-payment-intent-succeeded, webhook-dedupe, webhook-replay"
  requires: "code-reading, test-execution"
  example-task: "Our SaaS lets customers register a URL to receive order.paid events, and we also consume Stripe and GitHub webhooks. Customers report double fulfilment and missing events, our Express handler rejects about 2% of Stripe signatures, and a pen test hit 169.254.169.254 through the webhook URL field. Redesign the sender, the receivers and the tests."
  resources: "references/webhook-tables.md"
  status: "verified"
  verified-by: "compared the current Stripe, GitHub, Slack, Standard Webhooks and OWASP SSRF documentation and the stripe-python and standardwebhooks source, and recomputed the GitHub, Slack and Standard Webhooks test vectors, the JSON, delimiter, URL and address results"
  sources-checked: "2026-12-25"
  not-checked: "the timing results of stripe-python and standardwebhooks were compared with their source, not run again; the glibc address forms were not repeated"
---

# Deliver and verify webhooks

Use when building or reviewing anything that receives HTTP callbacks from
another system (payment, Git, chat, auth, email providers, partners) or that
lets your users register URLs your servers will call. Also use when
signature checks fail intermittently, events get processed twice or not at
all, a handler times out, a provider disables your endpoint, or a security
review reports forged callbacks, replays or SSRF through a URL field. Inputs
are the provider or your own signing scheme, the framework and every proxy
between the internet and the handler, what each event triggers downstream,
current duplicate and failure rates, and for senders the network the
delivery workers sit in. Produce the signing or verification scheme, the
receive flow, the dedupe and ordering rules, the delivery and retry policy,
the egress controls, and tests.

## Knowledge that changes decisions

A webhook is an unauthenticated POST from the internet until a signature
proves otherwise; without one, anyone who learns the URL can trigger
fulfilment or grant access (Stripe docs). The common shape across providers
is an HMAC-SHA256 over a timestamp (or id and timestamp) and the raw body:
Stripe signs `t.body` and sends `t=...,v1=...`; Slack signs
`v0:timestamp:body`; Standard Webhooks 1.0 signs `msg_id.timestamp.body`
and sends `webhook-id`, `webhook-timestamp` and a space-separated
`webhook-signature` list of `v1,<base64>` (HMAC) or `v2a,<base64>` (Ed25519
over the SHA-256 hash of `endpoint_id.msg_id.timestamp.body`; since November
2026 it replaces `v1a`, which did not cover the endpoint). GitHub signs only the body (`X-Hub-Signature-256: sha256=<hex>`),
so a captured GitHub delivery stays valid forever and the only replay
defence is remembering `X-GitHub-Delivery`, which redeliveries reuse. The
vendor test vectors reproduce exactly with Python `hmac` (checked
2026-10-07): GitHub's `It's a Secret to Everybody` / `Hello, World!` gives
`757107ea...3e17`, Slack's documented example gives `a2114d57...b503`.

The signature covers bytes, not meaning. Any framework that parses JSON or
form data before you read the body, a proxy that re-encodes, or code that
verifies `json.dumps(json.loads(body))` breaks verification: Python's
default dump changed spacing, turned `é` into `\u00e9` and `1.10` into
`1.1`, so the HMAC no longer matched (local test). Intermittent failures
that track non-ASCII names or decimals are this bug, not a wrong secret.
Read the raw body once, verify, then parse those same bytes.

Compare in constant time (`hmac.compare_digest`, `crypto.timingSafeEqual`,
`secure_compare`); `==` leaks how many leading bytes matched and turns the
endpoint into a signing oracle (Standard Webhooks, GitHub). Accept only
schemes you expect: Stripe test events also carry a fake `v0`, and a header
with only `v0` was rejected by stripe-python 16.0.0 ("No signatures found
with expected scheme v1"); a hand-rolled verifier that accepts any scheme
invites downgrade. Fields concatenated with a delimiter must not contain
it: if the id may contain `.`, then id `msg_x`, timestamp `1674087231`,
body `9.{...}` and id `msg_x.1674087231`, timestamp `9`, body `{...}` sign
the identical string (local test). Generate ids and timestamps yourself and
validate their character set on receipt.

The timestamp bounds replays only if checked in both directions with a
non-zero window. Stripe, Slack and the standardwebhooks library default to
five minutes; standardwebhooks 1.1.0 accepted 299 s and rejected 301 s old
and 301 s in the future. In stripe-python 16.0.0 a tolerance of `0` or
`None` accepted a ten-day-old signed payload, matching Stripe's warning
that 0 disables the check. The window needs synced clocks (NTP) on the
receiver, and retries are re-signed with a fresh timestamp (Stripe), so a
short window does not drop late retries. Inside the window a captured
request can still be replayed; the id dedupe below closes that gap.

Delivery is at least once and unordered. Stripe states it does not
guarantee order, that `created` has one-second resolution so it cannot
order or dedupe events, and that two separate Event objects can describe
the same change; GitHub redeliveries keep the delivery id. So dedupe on the
event id by inserting it under a unique constraint in the same transaction
as the effect (or before enqueueing), never by "check, process, then
store", which lets two concurrent deliveries both pass the check (the
published webhook-handler-patterns skill recommends storing the id after
processing). Make the effect itself idempotent for the
two-events-one-change case, keyed by object id plus event type or a
version. For order, prefer thin payloads (Standard Webhooks, Stripe's
recommended thin events): treat the event as "something changed about X",
fetch X's current state from the API, and apply it only if its version is
newer than what you hold.

Senders measure success as a 2xx within a deadline: GitHub drops the
connection after 10 seconds, Standard Webhooks suggests 15 to 30 seconds,
and Stripe counts timeouts as failures. Slow work inside the request
causes timeouts, retries and duplicates together. Acknowledge after
verifying and durably enqueueing, then process from the queue. Stripe
counts every non-2xx including 3xx and 4xx as failed and retries live
events for up to three days; Standard Webhooks treats 3xx as failure,
`410 Gone` as "disable this endpoint", 429/502/504 as "throttle", and
honours `Retry-After`. Returning 400 on a bug therefore buys three days of
retries, while returning 200 on a failure loses the event unless you can
replay it later. Exempt the route from CSRF middleware and from body
parsers, not from authentication.

Secrets need rotation without downtime: providers sign with old and new
secrets during an overlap (Stripe up to 7 days, one signature per active
secret; Standard Webhooks sends a space-separated list), and the receiver
accepts if any signature matches a secret it trusts. Use a separate secret
per endpoint (Stripe, Standard Webhooks); a shared secret lets one
customer forge events to another. When you do not control both ends,
asymmetric Ed25519 means receivers hold only a public key, which must come
from a trusted list, never from a request header. One `v2a` key pair can serve
all endpoints, but only if the receiver takes the endpoint id from its own
configuration, never from the request. IP allowlists and mutual
TLS (Slack) are extra layers, not substitutes, and allowlists go stale when
providers change ranges (GitHub `/meta`).

As a sender, a user-supplied URL makes your delivery worker a proxy into
your own network (OWASP SSRF Cheat Sheet, Standard Webhooks). Validating
the hostname is not enough: DNS can rebind between check and connect, so
resolve once, check every A and AAAA answer, and connect to that checked
IP while keeping the hostname for Host, SNI and certificate checks; apply
the same check to retries. Do not follow redirects. Parsers disagree:
CPython's `urlsplit("http://example.com\\@evil.com").hostname` returned
`evil.com` while WHATWG parsers read `example.com`, and glibc resolved
`0x7f.1`, `2130706433`, `0177.0.0.1` and `127.1` to 127.0.0.1 (local
tests). Use the address library's "global" test, not "private":
`100.64.0.1` (carrier-grade NAT) was neither private nor global in Python
3.13.5 and 3.14.5, and `64:ff9b::7f00:1`, the NAT64 form of 127.0.0.1, was
reported global, so networks with NAT64 need an explicit block on `64:ff9b::/96`.
OWASP and Standard Webhooks recommend a filtering egress proxy (Stripe's
smokescreen) and a delivery subnet that cannot reach internal services,
plus IMDSv2 on AWS. See [webhook tables](references/webhook-tables.md)
for provider formats, status handling, a retry schedule and the address
ranges.

## Method

1. Inventory every inbound callback route and every place your system
   calls a user-supplied URL. For each, record the provider's signing
   scheme, the id header, retry behaviour, response deadline, and which
   middleware and proxies touch the request before your code.
2. Receiver order: capture the raw body bytes before any parser; reject
   oversize bodies; parse the signature header and keep only expected
   schemes; check the timestamp against a non-zero window in both
   directions (none exists for GitHub); compute the HMAC over the exact
   provider string with each active secret and compare in constant time;
   only then parse the same bytes. Prefer the provider's official verifier
   and pass it the raw body and an explicit tolerance.
3. Dedupe atomically: insert the event or delivery id into a table with a
   unique constraint (or an atomic set-if-absent with a TTL longer than the
   provider's retry span) in the same transaction as enqueueing; on
   conflict return 2xx without reprocessing. Key downstream effects by
   object id and version so two different events for one change apply
   once.
4. Acknowledge fast: after verify and durable enqueue, return 2xx well
   inside the shortest provider deadline. Process from the queue with
   retries and a dead-letter path. Return non-2xx only when you want the
   provider to retry; log every rejection with reason, never the secret.
5. Handle order: treat each event as a hint, re-fetch current state for
   thin events or when a full payload is older than your stored version,
   and ignore stale versions. Check event type and action fields
   explicitly and accept unknown types without failing.
6. Sender signing: per-endpoint secrets of 24 to 64 random bytes shown
   once with a `whsec_` style prefix, or an Ed25519 key pair (`v2a`, with the
   endpoint id in the signed content); sign `id.timestamp.body` over the exact
   bytes sent; ids you generate with no
   delimiter characters; a fresh timestamp and signature per attempt with
   the same id; multiple signatures during rotation; event type filters
   per endpoint; small payloads, thin by default.
7. Sender delivery: write the event to an outbox in the transaction that
   causes it; deliver per endpoint from a worker with a 15 to 30 second
   timeout, no redirect following, and isolation so one slow endpoint
   cannot starve others; retry non-2xx with exponential backoff and jitter
   over about three days, honour `Retry-After` and slow down on 429/502/504,
   disable on `410` or after persistent failure and notify the owner;
   expose delivery logs and manual replay by id and time range.
8. Sender egress: accept only https URLs on allowed ports; resolve,
   require every resolved address to be global and outside your blocked
   ranges (metadata, loopback, RFC 1918, CGNAT, link-local, ULA, NAT64,
   multicast), connect to the checked IP, re-check on each attempt, route
   through an egress proxy in a subnet without internal access, and
   enforce IMDSv2. Re-validate stored URLs at send time, not only on
   save.
9. Test: vendor test vectors; a re-serialized or whitespace-changed body
   fails; a non-ASCII body verifies end to end through the real middleware
   stack; a missing, `v0`-only or wrong-scheme header fails; timestamps at
   window plus and minus one second; tolerance can never be configured to
   0; a replayed id inside the window is processed once, including two
   concurrent deliveries; delimiter-in-id is rejected; rotation with old,
   new and both signatures; out-of-order events converge to the latest
   state; handler returns within the deadline under load; and an SSRF
   suite (metadata IP, decimal, hex, octal, `127.1`, IPv4-mapped IPv6,
   NAT64, CGNAT, a DNS name that resolves private, a redirect to an
   internal host, the backslash-userinfo URL).

## Boundaries and failure modes

Typical failures: no signature check or checking a static token in the
URL; verifying a parsed and re-serialized body, or a body-parser registered
before the webhook route; `==` on signatures; trusting the legacy SHA-1
header or any `v*` scheme; timestamp tolerance of 0 or None, or only
checking the past; no dedupe for GitHub-style body-only signatures;
check-then-insert dedupe; dedupe TTL shorter than the retry span; using
event timestamps to order or dedupe; doing slow work before responding,
then blaming the provider for duplicates; returning 200 on failures with
no replay path; one secret shared across customers; rotating secrets by
hard cutover; a public key taken from the request; as sender, following
redirects, checking the hostname but connecting to a second DNS answer,
using an "is private" check that misses CGNAT and NAT64, delivery workers
inside the production network, one global queue where a slow endpoint
blocks everyone, retrying forever or never disabling dead endpoints, and
signing a different serialization than the one sent.

Retry timing math and jitter belong to the backoff and timeouts skill;
idempotent effects and idempotency keys to the idempotency keys skill;
the sender's write-then-publish step to the transactional outbox skill;
limiting inbound or outbound rates to the rate limits skill; payload schema
changes to the API contract evolution skill; clock handling to the time and
time zones skill; dedupe races to the race conditions skill. Choosing a
webhook gateway vendor, message brokers, OAuth app installation and
provider-specific event catalogs are out of scope.

Completion means every inbound route verifies raw bytes with the expected
scheme, a bounded two-sided timestamp window where the provider supports
one, and rotation-safe secrets; dedupe is atomic on the provider id with a
TTL covering retries; handlers acknowledge within the deadline and process
from a queue; order is never assumed; senders sign per endpoint, retry with
backoff, disable dead endpoints and offer replay; outbound delivery is
pinned to checked global addresses through an isolated egress path without
redirects; and the tests above run in CI.
