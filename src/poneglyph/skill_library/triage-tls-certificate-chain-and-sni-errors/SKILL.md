---
name: triage-tls-certificate-chain-and-sni-errors
description: "use this when HTTPS clients fail with `CERTIFICATE_VERIFY_FAILED`, `unable to get local issuer certificate`, hostname mismatch, or wrong-certificate errors and you need to inspect the live chain and SNI handshake with `openssl s_client`. Not for issuing new ACME certificates from scratch."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, tls, ssl, networking, security, debugging"
  example-task: "Your Python client fails with `unable to get local issuer certificate` against a server that loads fine in Chrome; inspect the missing intermediate cert with openssl."
---
# Triage TLS certificate chain, expiry, and SNI errors

## When to use / not
- Use to diagnose HTTPS/TLS handshake and certificate verification failures across browsers, CLIs, and backend services.
- Not for bypassing verification (`verify=False` / `curl -k`—never disable TLS verification in production to 'fix' an error).

## Steps
1. **Inspect the live handshake with explicit SNI and strict hostname/chain verification:** run `openssl s_client -connect host:443 -servername host -verify_hostname host -verify_return_error -CAfile <trust-bundle> -showcerts </dev/null`—SNI selects the virtual host, while `-verify_hostname` and `-CAfile`/`-CApath` test name matching and chain trust against your intended trust store.
2. **Separate the four failure causes cleanly:** (1) **Validity dates** (`notBefore`/`notAfter` and client clock skew), (2) **Hostname/SAN match** (test `-verify_hostname` separately from SNI), (3) **Complete intermediate chain**, and (4) **Client trust store**.
3. **Spot missing intermediates:** browsers often cache intermediates or fetch them via AIA, masking a broken server config, while `curl`, Python, Go, and Node fail strictly with `unable to get local issuer certificate`—confirm the server serves `fullchain.pem` (leaf + intermediates, **never** the self-signed root) in order.
4. **Check client trust store mismatches:** verify whether the client uses OS CA certificates, a bundled CA file (Python `certifi`, Node `NODE_EXTRA_CA_CERTS`, Go `SSL_CERT_FILE`), or sits behind a corporate TLS-inspecting proxy whose internal root CA is missing from the container.
5. **Verify protocol and cipher compatibility** (`-tls1_2` / `-tls1_3`) if the handshake drops before certificates are even exchanged.
6. After fixing the server chain or client trust bundle, re-verify cleanly with `curl -vI https://host` and confirm `Verify return code: 0 (ok)` in `openssl s_client`.

## Pitfalls
- 'Fixing' a TLS error by setting `verify=False`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, or `curl -k`—silently exposes traffic to trivial MITM attacks.
- Deploying `cert.pem` instead of `fullchain.pem` in Nginx/HAProxy, which passes in Chrome but breaks every backend API client.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
