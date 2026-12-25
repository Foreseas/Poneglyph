# Idempotency-key decision tables and counterexamples

Companion to `design-idempotency-keys`. TTLs and status codes follow Stripe,
Adyen, AIP-155, IETF draft-ietf-httpapi-idempotency-key-header, and AWS
Lambda Powertools — confirm against your published API contract.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Client Idempotency-Key / request_id; dedup store; response replay; fingerprint; TTL | **this skill** |
| Retry timing, jitter, budgets, deadlines | `design-backoff-and-timeouts` |
| DB+broker dual-write → outbox row + relay | `design-transactional-outbox` |
| Multi-step compensate / pivot / retryable saga | `design-saga-compensation` |
| Webhook verify, delivery, at-least-once callbacks | `deliver-and-verify-webhooks` |
| Row CAS / SELECT FOR UPDATE / lost update | `prevent-database-race-conditions` |
| Per-client RPS admission | `design-rate-limits` |

## Request flow states

| Seen before? | Fingerprint | Action | Typical HTTP |
| --- | --- | --- | --- |
| No | — | Put IN_PROGRESS → execute → COMPLETE + cache | 2xx / 4xx / 5xx from handler |
| COMPLETE, not expired | Match | Replay cached status+body | Same as first (Stripe v1) |
| COMPLETE, not expired | Mismatch | Reject misuse | 422 (IETF) / idempotency_error (Stripe) |
| IN_PROGRESS, not expired | Match | No second execute | 409 Conflict |
| IN_PROGRESS, not expired | Mismatch | Reject | 422 |
| COMPLETE expired / pruned | — | Treat as first request | New execution |
| IN_PROGRESS past in_progress TTL | — | Reclaim; execute again | New execution (Powertools) |
| Key missing, required | — | Reject | 400 |
| Key missing, optional | — | Execute without dedup | Handler status |
| Method GET/DELETE | — | Ignore key | Handler status |

Lab: 1–2, 3, 5, 4, 13, 7–8, 9–10.

## Industry parameters

| Source | Header / field | TTL | Notes |
| --- | --- | --- | --- |
| Stripe API v1 | `Idempotency-Key` | ≥24h then prune | UUID4; ≤255 chars; no PII; caches errors; POST only |
| Adyen | `Idempotency-Key` | 7–14 days | ≤64 chars; company-account scope; concurrent → 409/422 |
| Shopify Payments | key / `unique_token` | (product-specific) | Concurrent → 409; IncomingRequest per client+key |
| Shopify GraphQL Admin | `@idempotent(key:)` directive | 24h from the original request | Concurrent → `IDEMPOTENCY_CONCURRENT_REQUEST`; the replay is rebuilt from current records and can differ from the first response |
| Google AIP-155 | `request_id` | "reasonable" | Optional; must guarantee idempotency if set; UUID4 |
| AWS Powertools | derived hash or event subset | Default 3600s | IN_PROGRESS lock; delete on exception; payload validation JMESPath |
| IETF draft | `Idempotency-Key` Structured Field | Resource-defined | 400 missing; 422 reuse+diff payload; 409 in flight |

## Store record fields

| Field | Role |
| --- | --- |
| `scope#client_key` | Composite primary key (tenant/account + client key) |
| `fingerprint` / validation hash | Detect key reuse with different body |
| `status` | `IN_PROGRESS` \| `COMPLETE` \| `UNKNOWN` |
| `expires_at` | Result TTL; after this, new execution allowed |
| `in_progress_expires_at` | Shorter lock TTL for crashed workers |
| `response` (status, body, headers) | Replay payload (include 5xx for Stripe-v1 style) |

## Client rules

| Do | Don't |
| --- | --- |
| Mint UUID4 once per user action | Generate a new key on each transport retry |
| Persist key across process restart until success or TTL | Embed email/PAN in the key |
| Retry 409 after short backoff with **same** key | Retry 422 without changing key or fixing body |
| Send key on all POST/PATCH that create effects | Send key on GET hoping for caching |
| Keep retries inside published TTL | Assume infinite server memory |

## Counterexamples

| Anti-pattern | What goes wrong | Fix |
| --- | --- | --- |
| New UUID per HTTP attempt | Double charge on timeout retry | Stable key per logical op (lab 2) |
| Key-only dedup, ignore body | Amount change silently ignored or wrong | Fingerprint compare (lab 3) |
| No in-progress lock | Two workers both charge | 409 + lock (lab 5, 16) |
| Unscoped global keys | Cross-tenant replay / leak | Composite scope (lab 6) |
| TTL ≪ client retry window | Second charge after prune | TTL ≥ retry horizon (lab 4) |
| Eternal IN_PROGRESS | Dead key after worker kill | in_progress TTL / delete on fail (lab 12–13) |
| Cache success only | Retry after 500 creates new work | Cache errors too (lab 11) |
| Short predictable keys | Enumeration of store | Entropy gate (lab 14) |
| Entire event as Powertools key incl. timestamp | Every retry unique | Stable subset / header field |
| Outbox without edge idempotency | Relay redelivery doubles payment API call | Key derived from event id |

## Observability

| Metric | Use |
| --- | --- |
| `idempotency_first_total` | Throughput of new keys |
| `idempotency_replay_total` | Retries saved |
| `idempotency_mismatch_total` | Client key misuse |
| `idempotency_conflict_total` | Concurrent in-flight |
| `idempotency_store_errors_total` | Persistence failures (fail closed for operations that promise no duplicates) |
| Latency of store get/put | Hot path cost |

## Primary sources

| Source | URL |
| --- | --- |
| Stripe Idempotent Requests | https://docs.stripe.com/api/idempotent_requests |
| Stripe advanced error handling (idempotency) | https://docs.stripe.com/error-low-level |
| Google AIP-155 Request identification | https://google.aip.dev/155 |
| IETF Idempotency-Key header draft-09 (21 Nov 2026, still a draft; value is an RFC 9651 Structured Field String) | https://datatracker.ietf.org/doc/html/draft-ietf-httpapi-idempotency-key-header-09 |
| AWS Powertools Idempotency (Python) | https://docs.aws.amazon.com/powertools/python/latest/utilities/idempotency/ |
| Adyen API idempotency | https://docs.adyen.com/development-resources/api-idempotency |
| Shopify idempotent requests | https://shopify.dev/docs/api/usage/idempotent-requests |
| Shopify `@idempotent` mutations | https://shopify.dev/docs/api/usage/implementing-idempotency |
| Shopify eng: resilient GraphQL idempotency | https://shopify.engineering/building-resilient-graphql-apis-using-idempotency |
