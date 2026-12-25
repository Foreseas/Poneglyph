# Secret-rotation decision tables and counterexamples

Companion to `rotate-secrets-without-downtime`. Numbers and rules follow AWS
Secrets Manager rotation strategies and Lambda stages, Google Cloud KMS key
rotation / envelope encryption, HashiCorp Vault leases, RFC 7517 `kid`
rollover, and JWKS overlap practice (token TTL + cache TTL + safety). "Lab"
refers to checks of an earlier lab script (39/39) that is not part of this
library.

## Ownership vs sibling skills

| Concern | Owner |
| --- | --- |
| Dual-credential / staged overlap, consumer reload-before-revoke, dual DB users, JWKS publish-before-sign window, envelope KEK re-wrap, stale-version telemetry, incident vs scheduled revoke | **this skill** |
| JWT alg pinning, signature, `aud`/`iss`/`exp`, JWKS fetch cooldown, alg confusion | `verify-jwt-tokens` |
| Human password hashing (Argon2id, salt, pepper, rehash-on-login) | `store-and-verify-passwords` |
| Server session ID regeneration, cookie flags, idle/absolute timeouts | `secure-session-management` |
| OAuth refresh rotation and reuse detection | `secure-oauth-authorization-flows` |

## Staging state machine (create / set / test / finish)

| Step | Label action | On failure |
| --- | --- | --- |
| createSecret | Write new value as `AWSPENDING` | Retry; pending enables idempotency |
| setSecret | Apply pending to DB/API (dual-accept or dual-user) | Abandon; leave `AWSCURRENT` |
| testSecret | Authenticate with pending | Abandon; do not finish |
| finishSecret | Move `AWSCURRENT` → new; old gets `AWSPREVIOUS` | N/A if test passed |

Invariant: a failed test leaves `AWSCURRENT` unchanged (lab rollback).

## Overlap window formulas

| Secret class | Minimum overlap |
| --- | --- |
| API key / DB password (static) | `max(consumer_reload, rolling_restart) + safety` |
| JWT signing key (JWKS) | Before the first signature with the new key: one `JWKS_cache_TTL`. After the switch: `max_token_TTL + JWKS_cache_TTL + safety` |
| Vault dynamic lease | Remaining lease TTL at rotation (≥ worst-case rollout) |
| Envelope KEK | Time to re-wrap all DEKs + confirm zero old-version refs |

Example JWKS: token 15 min, cache 60 min, safety 10 min → overlap ≥ 85 min
(lab overlap math).

## Dual-user (alternating) cycle

| Cycle | Idle user rotated | Secret points at | Still valid |
| --- | --- | --- | --- |
| N | `app_b` password set | `app_b` | `app_a` (old) and `app_b` (new) |
| N+1 | `app_a` password set | `app_a` | `app_b` (old) and `app_a` (new) |

Never rotate the user the secret currently names first without an overlap
path — that recreates single-user cutover (lab dual-user).

## Envelope: re-wrap vs re-encrypt

| Action | Touches | When to use |
| --- | --- | --- |
| Create new KEK version (primary) | KMS metadata only | Scheduled hygiene |
| Re-wrap DEK | Wrapped DEK blob only; ciphertext unchanged | Before destroying old KEK version |
| Re-encrypt payload with a new DEK | Full ciphertext | Compromised DEK, suspected misuse of the KEK that wrapped it, or algorithm migration |
| Destroy old KEK version | KMS | Only after zero remaining wraps reference it |

Destroy-before-rewrap ⇒ permanent data loss for those rows (lab envelope).

## JWKS publisher sequence

| Order | Action | Why |
| --- | --- | --- |
| 1 | Generate key N+1; distinct `kid` | Avoid collision with cached material |
| 2 | Publish N+1 in JWKS (not yet signing) | Verifiers can warm caches |
| 3 | Wait at least one full JWKS cache TTL | Warm caches do not contain N+1 before that |
| 4 | Sign new tokens with N+1 | Old tokens still verify via N |
| 5 | Wait full overlap window | Token TTL + cache + safety |
| 6 | Remove N from JWKS; destroy private N | Safe only after window |

Publish-after-sign or remove-early breaks verifiers (lab JWKS).

## Scheduled vs incident revocation

| Trigger | Overlap | Consumer gate |
| --- | --- | --- |
| Scheduled hygiene | Full formula above | Wait stale_count → 0 or timer |
| Suspected leak / theft | ~0 after forced reload | Restart/push first, then revoke |

## Counterexamples (lab-backed)

| Anti-pattern | What breaks | Lab |
| --- | --- | --- |
| Single-value cutover, no overlap | Stale consumers 401 until reload | cutover |
| Revoke `AWSPREVIOUS` while pods cache it | Dual store useless; denies | revoke-before-reload |
| Sign with the new key right after publishing it (ignore JWKS cache) | Warm caches do not know the new `kid`; fresh tokens rejected | (WorkOS, Zalando) |
| Re-wrap DEKs after a suspected KEK misuse | The exposed DEKs still decrypt the payloads | (follows from the envelope design) |
| Reuse `kid` for new material | Cached map wrong | kid collision |
| Destroy KEK-v1 before DEK rewrap | Undecryptable rows | envelope |
| finishSecret after failed testSecret | Current becomes bad | rollback |
| Env-only secret, no restart in window | Process keeps old value | (ops; see K8s volume delay) |
| Vault `default_ttl` < rollout | Old pods lose DB auth mid-deploy | (Vault lease) |
