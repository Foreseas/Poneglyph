---
name: debug-tls-handshakes-with-openssl
description: "use this when HTTPS or another TLS connection fails (certificate errors, handshake failure, wrong SNI, expired or incomplete chain, protocol mismatch) and you need to inspect it with openssl s_client and x509. Not for issuing or renewing certificates (see manage-tls-certificates)."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "tls, openssl, https, certificates, troubleshooting"
  example-task: "Find why a client says 'unable to get local issuer certificate' for api.example.com while browsers work."
---
# Debug TLS handshakes with openssl

## When to use / not
- Use for diagnosing servers and clients.
- Not for certificate issuance (see manage-tls-certificates).

## Steps
1. Connect with SNI AND strict hostname/chain verification: `openssl s_client -connect api.example.com:443 -servername api.example.com -verify_hostname api.example.com -verify_return_error -showcerts </dev/null` (SNI alone selects the vhost certificate and does NOT verify hostname identity).
2. Read "Verify return code": 0 ok; 20/21 usually means the server does not send the intermediate certificate.
3. Inspect the leaf: openssl x509 -noout -subject -issuer -dates -ext subjectAltName (host must be in SAN, not just CN).
4. Test protocols: add -tls1_2 or -tls1_3; "no protocols available" means the client or server disabled them.
5. For mTLS add -cert client.pem -key client.key and look for "certificate required" alerts.
6. Check the client clock and CA bundle (stale containers lack new roots).

## Pitfalls
- Omitting -servername: you see the default vhost certificate and chase the wrong problem.
- Including the root in the served chain: harmless but hides that the intermediate is missing.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
