---
name: manage-tls-certificates
description: "Use this when issuing, renewing, serving or trusting TLS certificates: ACME automation, expired or soon-to-expire certificates, private CAs for internal services, clients failing with certificate verify errors, or code that disables verification. Covers shrinking maximum lifetimes (200 days from March 2026 down to 47 days by 2029), the end of CA expiry emails and OCSP at Let's Encrypt, renewal timing with ACME ARI, serving the full chain, SAN and wildcard rules, adding a private CA without replacing the public bundle, reloading after renewal, and expiry monitoring."
metadata:
  version: "0.1.0"
  tags: "tls, ssl, certificate, x509, acme, lets-encrypt, certbot, renewal, certificate-expiry, private-ca, ca-bundle, certificate-chain, intermediate, san, wildcard, verify-false, insecureskipverify, truststore, caa, ari, short-lived-certificates"
  requires: "code-reading"
  example-task: "A developer fixed SSL errors with verify=False for calls to services on our private CA, and last year a silently failed certbot renewal took the public site down; design certificate management for 2026 and later."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 18/20 without"
  sources: "CA/Browser Forum ballot SC-081 (validity reduction schedule), Let's Encrypt announcements (end of expiry emails 2025, OCSP end 2025), RFC 8555 ACME, RFC 9773 ACME Renewal Information, Python requests and ssl docs, Node.js NODE_EXTRA_CA_CERTS docs"
  not-checked: "exact dates of future Let's Encrypt default lifetime changes; every language's trust store behaviour"
---

# Manage TLS certificates

Inputs: every endpoint with its certificate source (public ACME CA, commercial
CA, private CA, mesh), every client stack that connects, renewal tooling, and
how services load certificates. Output: automated renewal, correct chains and
trust, and monitoring that would have caught the last outage.

## Facts that changed (check dates)

| Change | Effect |
| --- | --- |
| CA/Browser Forum SC-081: max public TLS validity 200 days from 2026-03-15, 100 days from 2027-03-15, 47 days from 2029-03-15 | manual renewal stops being viable; automate everything |
| Let's Encrypt stopped expiry reminder emails (2025) | your own monitoring is the only warning |
| Let's Encrypt ended OCSP and removed OCSP URLs (2025) | do not build on OCSP stapling for those certs; revocation via CRLs |
| ACME Renewal Information (RFC 9773) | let the CA suggest the renewal window; renew early on mass revocation |

## Rules

- Automate issuance and renewal (ACME client or cloud certificate manager); renew at about two thirds of lifetime, or at a random time inside the window ARI suggests (RFC 9773), retry with backoff, and alert on any failed renewal, not just on expiry.
- After renewal, reload every consumer (web server reload, app restart or hot reload); a renewed file on disk is not a served certificate. Monitor the certificate actually served on each endpoint from outside.
- Serve the full chain: leaf plus intermediates, not the root. Browsers may fetch a missing intermediate; curl, Java, Python, Go and mobile clients fail.
- Hostnames must be in the Subject Alternative Name: RFC 9525 forbids CN matching and most clients ignore it, but a Python `ssl` client still accepts a CN-only certificate (reproduced), so never depend on either behavior. A wildcard covers exactly one label (`*.example.com` does not cover `example.com` or `a.b.example.com`).
- Never ship `verify=False`, `InsecureSkipVerify: true`, `NODE_TLS_REJECT_UNAUTHORIZED=0` or trust-all managers. Trust the private CA explicitly instead.
- Adding a private CA: `REQUESTS_CA_BUNDLE` replaces the default bundle in requests, and `SSL_CERT_FILE` overrides OpenSSL's default file (the default directory still loads unless `SSL_CERT_DIR` is set), so concatenate public roots plus your CA or use the OS store (`truststore`) and test each client; `NODE_EXTRA_CA_CERTS` adds to Node's roots, but an explicit `ca` option replaces them; Java needs the CA in the truststore the JVM actually uses.
- Do not pin leaf certificates or intermediates in clients; with short lifetimes and CA changes pinning causes outages. Pin at most to your own CA for internal mTLS, and check the extended key usage: Let's Encrypt ended TLS client-auth certificates (final date 8 July 2026), so mTLS client certificates need a private CA.
- Publish CAA records naming the CAs allowed to issue; watch Certificate Transparency logs for unexpected certificates.
- Private CA: short-lived leaf certificates issued automatically (mesh, internal ACME), root key offline, documented rotation (overlapping trust during a root change), a tested response to a leaked private key (revoke, reissue, replace), and narrowly scoped DNS-01 credentials.

## Verify

```sh
# a pipeline's status is the last command's: it hides a failed handshake or verification
openssl s_client -connect example.com:443 -servername example.com -verify_return_error -verify_hostname example.com </dev/null >/dev/null 2>&1 || echo "verify failed"
openssl s_client -connect example.com:443 -servername example.com </dev/null 2>/dev/null | openssl x509 -noout -dates -ext subjectAltName
curl -sS https://internal.example.test -o /dev/null || echo "curl failed: $?"   # 60 = verification failed
```

- Alert when any served certificate has less than one third of its lifetime left (absolute days stop working as lifetimes shrink).
- Chain check with a strict client (curl or openssl with no AIA fetching) for every endpoint.

## Pitfalls

- Renewal cron that exits 0 on failure, or mails an address nobody reads.
- Load balancers or CDNs with their own uploaded copy that nobody renews.
- Containers built with an old CA bundle, failing when a CA changes roots.
