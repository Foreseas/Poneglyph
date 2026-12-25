---
name: rotate-secrets-without-downtime
description: "Rotate shared secrets, API keys, DB passwords, and signing keys with overlapping validity so consumers never see a hard cutover: keep two active versions (AWSPENDING/AWSCURRENT/AWSPREVIOUS or dual DB users A/B), publish the new credential before signing or authenticating with it, size the overlap as max(consumer_reload, token_TTL)+cache_TTL+safety (kid/JWKS), reload every consumer before revoking the previous version, prefer envelope KEK re-wrap over full ciphertext re-encrypt, detect stale presenters by version/kid telemetry, rollback by abandoning pending when testSecret fails, and shorten overlap to zero only for incident revocation after a forced reload. Distinct from JWT claim verification (verify-jwt-tokens) and password hashing (store-and-verify-passwords). Python lab 39/39."
metadata:
  version: "1.0.3"
  tags: "secret-rotation, rotate-secrets, dual-credential, overlapping-validity, overlap-window, AWSPENDING, AWSCURRENT, AWSPREVIOUS, alternating-users, dual-user-rotation, database-credential-rotation, api-key-rotation, signing-key-rotation, kid, jwks-rotation, key-id, envelope-encryption, key-rewrap, re-wrap, kek-rotation, dek-wrap, consumer-reload, stale-consumer, revoke-before-reload, staged-rotation, createSecret, setSecret, testSecret, finishSecret, vault-lease, dynamic-secrets, zero-downtime-rotation, credential-rollover, key-rollover, aws-secrets-manager, cloud-kms, hashicorp-vault"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our RDS password rotates every 30 days via a single-user Lambda; during each window about 5% of pods 500 until restart. Design dual-credential / alternating-users rotation with AWSPENDING stages, a consumer reload gate before AWSPREVIOUS revoke, JWKS kid overlap math for the sibling signing key, envelope KEK re-wrap for encrypted columns, stale-consumer metrics, and the rollback path when testSecret fails."
  resources: "references/secret-rotation-tables.md"
  status: "verified"
  verified-by: "compared the staging steps, single and alternating user strategies, key rotation, envelope and re-encryption rules, lease behaviour, kid rules, JWKS overlap and Secret volume delay against the AWS Secrets Manager, Google Cloud KMS, HashiCorp Vault and Vault Secrets Operator docs, RFC 7517, RFC 7638, NIST SP 800-38D section 8.3, the WorkOS and Zalando articles and Ahmet Alp Balkan's measurement"
  sources-checked: "2026-12-25"
  not-checked: "the lab behind the lab notes (39/39) is not part of the library and was not repeated; nothing was run against a real provider"
---

# Rotate secrets without downtime

Use when a **shared secret, API key, database password, HMAC secret, or
asymmetric signing key** must change on a schedule or after a suspected leak
**without dropping live consumers**. Inputs are the secret type (single-value
vs dual-capable provider), how consumers learn new values (SDK poll, volume
mount, restart, push), cache/TTL and rollout duration, whether the provider
allows two valid credentials at once, and whether the trigger is scheduled
hygiene or incident response. Produce: a **dual-version state machine**
(pending / current / previous), an **overlap window** sized from consumer
reload and (for JWTs) token+JWKS-cache TTLs, a **reload-before-revoke** gate,
rollback when the pending version fails its test, stale-consumer detection,
and distinct paths for scheduled vs incident revocation.

**Cross-skill ownership.** Verifying a presented JWT once held (algorithm
pinning, `aud`/`iss`/`exp`, JWKS fetch with cooldown) is
`verify-jwt-tokens` — this skill owns **how signing keys and shared secrets
are rolled** so those verifiers keep working. Hashing human passwords at
login (Argon2id, salt, pepper, rehash-on-login) is
`store-and-verify-passwords` — pepper/KEK **version rotation** of a stored
hash wrapper can use this skill's envelope re-wrap pattern, but the password
verifier itself does not. Session ID regeneration on privilege change is
`secure-session-management`. OAuth refresh-token rotation and reuse detection
are `secure-oauth-authorization-flows`. **This skill owns overlapping-validity
rotation of machine secrets and keys:** dual credentials, staging labels,
consumer reload gates, kid/JWKS overlap windows, envelope KEK re-wrap, and
revoke-after-reload.

## Knowledge that changes decisions

- **Zero-downtime rotation is overlapping validity, not a faster cutover.**
  A single credential that flips from value A to B at the provider creates a
  race: any consumer still holding A fails until it reloads (lab cutover).
  The durable pattern is **two valid versions during a window**: publish or
  activate B while A still authenticates, wait until every consumer presents
  B (or the window covering worst-case reload expires), then revoke A.
  AWS Secrets Manager models this with version stages `AWSPENDING` →
  `AWSCURRENT` → `AWSPREVIOUS`; the alternating-users strategy keeps two DB
  logins so the outgoing password remains valid until the next cycle
  (AWS rotation strategy docs; lab dual-user + overlap).

- **Staging labels make rotation restartable and rollback-safe.** The AWS
  Lambda four-step contract is the reusable state machine even outside AWS:
  `createSecret` writes the new value under pending; `setSecret` applies it
  to the target; `testSecret` proves the pending value works; `finishSecret`
  moves current to the new version and previous to the old. A failure before
  finish leaves current unchanged — abandon pending rather than half-flipping
  (AWS rotate-secrets Lambda docs; lab rollback). Treat "pending stuck on a
  different version than current" as in-progress and do not start a second
  rotation.

- **Alternating (dual) users beat single-user password flips where a denied
  login hurts.** Single-user rotation changes the one password in the DB,
  then updates the secret: between those two writes callers can be denied.
  AWS calls that risk low, covers it with retries and finds single-user
  enough for most cases. Alternating users clone `user` → `user_clone` (or
  maintain `app_a` / `app_b` with identical grants) and alternate which idle
  user's password is rotated; after finish, **both** logins work until the
  next cycle replaces the idle one (AWS rotation strategies; lab dual-user).
  The price: a superuser credential in a second secret, and every later
  grant change has to be repeated on the clone. A database server that has
  not received the new password yet still denies it, so keep the retry.
  Prefer IAM auth or Vault dynamic roles when the platform supports them so
  static passwords shrink or disappear.

- **Size the overlap from the slowest consumer, not from hope.**
  `overlap ≥ max(rollout_or_reload_duration, max_token_TTL) + cache_TTL + safety`.
  For JWKS/signing keys (RFC 7517 `kid` rollover): publish the new public key,
  **wait at least one full JWKS cache TTL, and only then sign with it**,
  because a verifier with a warm cache does not know the new `kid` yet; keep
  the old `kid` until
  `retire_time + max_token_TTL + verifier_JWKS_cache_TTL + safety` (WorkOS /
  Zalando engineering practice; lab overlap math). Env-var-injected pods that
  only read at boot need a rolling restart inside the window; volume-mounted
  Secrets update in ~60–90s but apps must watch the mount (subPath never
  refreshes). Vault dynamic leases die at TTL/revoke — size
  `default_ttl` above worst-case rollout or old pods fail mid-deploy (Vault
  lease docs; in one reported case the Vault Secrets Operator, VSO, saw a
  renewal cut from 86,400 s to 23,192 s and restarted the deployment).

- **Reload before revoke; measure stale presenters.** Emit the secret
  **version id** or JWT `kid` on every auth success. Revoke previous only when
  stale presentations hit zero (or the overlap timer fires with an explicit
  accept-risk). Revoking previous while telemetry still shows the old version
  is the classic outage (lab revoke-before-reload). For incident response,
  force-reload / restart first, then revoke with near-zero overlap; do not
  pretend a scheduled multi-hour window applies to a leaked key.

- **Envelope encryption: rotate the KEK by re-wrapping DEKs, not by
  re-encrypting every byte.** Cloud KMS / envelope practice: data-encryption
  keys wrap payloads; a key-encryption key wraps DEKs. Creating a new KEK
  version does **not** re-encrypt stored data — old ciphertext stays
  decryptable via retained prior versions. **Re-wrap** (unwrap DEK with old
  KEK, wrap with new) lets you destroy old KEK versions after the rewrap
  sweep; destroying a KEK version still referenced by wrapped DEKs loses data
  (Google Cloud KMS key rotation + re-encrypt/rewrap docs; lab envelope).
  Full payload re-encrypt is not routine KEK hygiene. It is for a compromised
  DEK, an algorithm migration, or suspected misuse of the KEK: whoever could
  use the KEK could unwrap the DEKs, so re-wrapping them does not help and
  the payloads need new DEKs (Google: re-encrypt the data protected by a key
  you suspect was misused, then disable the old version).

- **Never reuse a `kid` for different key material.** RFC 7517: distinct keys
  in a JWK Set SHOULD use distinct `kid` values. Cached verifiers that map
  `kid → material` silently fail or accept the wrong key on collision; derive
  `kid` from a thumbprint (RFC 7638) or a monotonic version so id and material
  cannot drift (lab kid collision). Verification policy for tokens remains
  `verify-jwt-tokens`; this skill only owns the publisher-side rollover.

- **Dynamic leases invert the problem: expiry is automatic, overlap is the
  remaining TTL.** Vault promises validity only for the lease TTL; renew
  extends from *now*, and revoke invalidates immediately (Vault lease
  concept). Consumers must renew or replace before expiry. When an operator
  truncates renewal near `max_ttl`, the remaining TTL **is** the overlap for
  still-running processes — if a rollout is longer, old tasks die.
  Push/notify (VSO instant updates, Vault Enterprise only) shortens the gap
  when rotation is scheduled, but delivery is not guaranteed: keep a refresh
  interval (`refreshAfter`) as well.

## Method

1. Classify the secret: **dual-capable** (API keys with two active values, DB
   dual users, JWKS multi-key, KEK versions) vs **single-value** (one password
   that the provider replaces atomically). Prefer dual-capable or eliminate
   the static secret (IAM, workload identity, Vault dynamic).
2. Adopt a **pending → current → previous** stage machine. Write pending first;
   apply to the target; test with pending; only then promote current and demote
   previous. On test failure, abandon pending and keep current.
3. For databases, implement **alternating users** (identical grants on A/B;
   rotate the idle password; flip the secret's username). For API keys, create
   key B, configure consumers to accept A|B, deploy, disable A.
4. For signing keys, **publish new `kid` in JWKS before signing**, wait at
   least one JWKS cache TTL, switch signer, wait
   `overlap = token_TTL + JWKS_cache_TTL + safety`, then remove the old
   `kid`. Never recycle `kid` strings.
5. For envelope data keys, rotate KEK → **re-wrap DEKs** under the new version
   → confirm zero references to the old version → schedule destroy. Do not
   destroy early. After suspected KEK misuse, re-encrypt the payloads with
   new DEKs instead.
6. Wire **consumer reload**: SDK GetSecretValue on interval / notify, volume
   watch (not env-only), or rolling restart gated on a readiness check that
   presents the new version.
7. Gate revoke on **stale-version metrics == 0** or on the precomputed overlap
   timer with alerting. Log and page if revoke is attempted while stale > 0.
8. Split runbooks: **scheduled** uses full overlap; **incident** force-reloads
   then revokes immediately; record which path ran.
9. Prove with tests: overlap zero-failure under random reload times; cutover
   failures without overlap; revoke-before-reload counterexample; dual-user
   both-valid; JWKS window math; envelope rewrap vs destroy-early; rollback
   leaves current unchanged (lab 39 checks).

## Failure modes

- **Single-credential cutover** — provider replaces the only valid value;
  consumers with cached old value fail until reload (lab cutover).
- **Revoke previous before reload completes** — dual store present but
  `valid_at_provider=false` on previous; stale pods 401 (lab
  revoke-before-reload).
- **Signing right after publishing** — verifiers with a warm JWKS cache do
  not know the new `kid` yet and reject fresh tokens.
- **Removing the old key too early** — verifiers that refetch the JWKS no
  longer find the `kid` of tokens that are still live.
- **`kid` reuse** — cached JWKS maps the id to old material; new signatures
  fail or policy blurs (lab kid collision).
- **Env-var-only injection** — Kubernetes Secret update does not refresh
  process env; pods keep the old value until restart; subPath mounts never
  update.
- **Destroy KEK version before DEK rewrap** — ciphertext with wrapped DEKs
  under that version becomes permanently undecryptable (lab envelope).
- **finishSecret without testSecret** — promote a pending value that cannot
  authenticate; current is now bad and previous may already be revoked.
- **Second rotation while pending stuck** — concurrent rotators corrupt
  stages; treat orphan pending as in-progress or explicitly clear.
- **Vault lease TTL < rollout** — dynamic credential revoked under still-
  serving pods mid-deploy.
- **Treating JWT verification bugs as rotation bugs** — wrong `aud`/`alg` is
  `verify-jwt-tokens`; missing overlap is this skill.

## Application rules

- Prefer **rotate-secrets-without-downtime** when the bug is *how a machine
  secret or signing key is replaced while traffic continues*.
- Prefer **verify-jwt-tokens** when the bug is *accepting or rejecting a
  presented JWT* (alg, signature, claims, JWKS fetch policy).
- Prefer **store-and-verify-passwords** when the bug is *hashing or checking
  a human password*.
- Prefer **secure-session-management** when the bug is *server session ID
  lifecycle after login*.
- Prefer **secure-oauth-authorization-flows** when the bug is *refresh token
  rotation / reuse detection in an OAuth grant*.

## References

Staging state machine, overlap formulas, dual-user cycle, envelope rewrap
vs re-encrypt, and ownership map:
`references/secret-rotation-tables.md`.

## Sources

- AWS Secrets Manager — Lambda rotation strategies (single vs alternating users) —
  https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotation-strategy.html
- AWS Secrets Manager — Lambda rotation function steps (create/set/test/finish, AWSPENDING/CURRENT/PREVIOUS) —
  https://docs.aws.amazon.com/secretsmanager/latest/userguide/rotate-secrets_lambda-functions.html
- AWS Secrets Manager — Alternating users tutorial —
  https://docs.aws.amazon.com/secretsmanager/latest/userguide/tutorials_rotation-alternating.html
- Google Cloud KMS — Key rotation —
  https://docs.cloud.google.com/kms/docs/key-rotation
- Google Cloud KMS — Envelope encryption —
  https://docs.cloud.google.com/kms/docs/envelope-encryption
- Google Cloud KMS — Re-encrypting data —
  https://cloud.google.com/kms/docs/re-encrypt-data
- HashiCorp Vault — Lease, renew, and revoke —
  https://developer.hashicorp.com/vault/docs/concepts/lease
- HashiCorp Vault Secrets Operator — instant updates and `refreshAfter` —
  https://developer.hashicorp.com/vault/docs/deploy/kubernetes/vso/sources/vault
- HashiCorp Discuss — VSO lease renewal truncated (user report, VSO 0.4.0) —
  https://discuss.hashicorp.com/t/vault-secret-operator-throw-error-lease-renewal-duration-was-truncated/60424
- RFC 7517 — JSON Web Key (`kid` for rollover) —
  https://www.rfc-editor.org/rfc/rfc7517.html
- RFC 7638 — JWK Thumbprint (stable kid derivation) —
  https://www.rfc-editor.org/rfc/rfc7638.html
- Zalando Engineering — Automated JWK rotation —
  https://engineering.zalando.com/posts/2025/01/automated-json-web-key-rotation.html
- WorkOS — Developer's guide to JWKS (overlap window sizing) —
  https://workos.com/blog/developers-guide-jwks
- Ahmet Alp Balkan — Kubernetes Secret volume update delay —
  https://ahmet.im/blog/kubernetes-secret-volumes-delay/
- NIST SP 800-38D — GCM key lifetime / cryptanalysis motivation for rotation —
  https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-38d.pdf
