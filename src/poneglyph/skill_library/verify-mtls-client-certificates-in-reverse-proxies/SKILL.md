---
name: verify-mtls-client-certificates-in-reverse-proxies
description: "use this when terminating mutual TLS (mTLS) at Nginx, Envoy, or HAProxy for partner webhooks or internal service-to-service APIs and needing strict CA verification, SAN/CN identity checks, stripped client-spoofed headers, and zero-downtime CA rotation. Not for basic Let's Encrypt server TLS."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, tls, mtls, nginx, reverse-proxy, certificates"
  example-task: "Configure Nginx to enforce mTLS client certificate authentication against a private partner CA and forward the verified certificate subject cleanly to the upstream app."
---
# Verify webhook TLS and mTLS client certificates in reverse proxies

## When to use / not
- Use when authenticating machine-to-machine APIs or high-security partner webhooks using X.509 client certificates at a reverse proxy.
- Not for consumer browser login flows (browsers have poor UX for client certificates) or plain one-way server HTTPS.

## Steps
1. **Configure strict CA verification at the reverse proxy:** in Nginx set `ssl_client_certificate /etc/nginx/certs/partner-ca-bundle.pem;`, `ssl_verify_client on;` (or `optional` ONLY if your app explicitly checks `$ssl_client_verify == SUCCESS`), and `ssl_verify_depth 2;`.
2. **Strip and overwrite ALL accepted identity headers unconditionally:** clear any client-supplied identity headers on every route and set only proxy-derived values (note: Nginx's `$ssl_client_fingerprint` is **SHA-1**, not SHA-256—validate an authorized SAN or compute SHA-256 from the verified leaf certificate in a trusted component), and block direct network access to the upstream port.
3. **Authorize the specific certificate identity (not just 'any cert signed by CA'):** allowlist an exact authorized **SAN DNS/URI** (or a SHA-256 leaf fingerprint computed from the verified leaf cert in a trusted component—not Nginx's SHA-1 `$ssl_client_fingerprint`) so no other cert signed by the same CA can impersonate the partner.
4. **Plan zero-downtime certificate & CA rotation:** bundle BOTH the current and next CA certificates in `partner-ca-bundle.pem` during rotation windows, reload gracefully (`nginx -s reload`), and remove the old CA only after all clients switch.
5. **Test valid AND rejected calls with `curl`:** verify `curl --cert client.pem --key client.key https://...` returns `200`, while missing, expired, revoked, wrong-CA, or unauthorized-SAN requests are rejected (either at the **TLS handshake before HTTP** or with HTTP `400`/`403` depending on proxy mode).

## Pitfalls
- Setting `ssl_verify_client optional;` and forgetting to enforce `$ssl_client_verify = SUCCESS` on the protected location — lets unauthenticated clients straight through.
- Passing `$ssl_client_s_dn` without verifying a specific CN/SAN allowlist when using a shared corporate/cloud CA.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
