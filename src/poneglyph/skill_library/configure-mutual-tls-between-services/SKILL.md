---
name: configure-mutual-tls-between-services
description: "use this when two services need mutual TLS, mandatory client certificates, SAN-based authorization and overlapping CA rotation. Configure Python ssl contexts and verify positive and negative cases with curl."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "mutual-tls, mtls, client-certificates, certificate-rotation, service-identity"
  example-task: "Require a certificate on the ingest endpoint and rotate the client issuer without interrupting trusted callers."
---

# Configure mutual TLS between services

## When to use

Use at the TLS termination point. Decide which verified workload may perform which operation. A proxy that terminates TLS must enforce this mapping or pass authenticated identity over a separately protected hop.

## Prerequisites

Use Python 3.12 ssl, OpenSSL 3.x and curl with PEM support. Provision separate server and client trust bundles, protected private keys and leaf-first chains. Require serverAuth with the service DNS SAN and clientAuth with one issuer-controlled URI SAN.

## Decision table

| Situation | Action |
| --- | --- |
| One client issuer controls the namespace | Require a valid client chain and exact allowed URI for each operation. |
| Multiple issuers can mint the same URI | Separate trust domains or bind policy to the validated issuer too. A URI alone is ambiguous. |
| Routine CA change | Expand verifier trust first, rotate credentials, drain sessions, then remove old trust. |

## Steps / commands

1. Inspect each leaf with `openssl x509 -in client.pem -noout -ext subjectAltName,extendedKeyUsage`, substituting its filename. Check the client chain with `openssl verify -purpose sslclient -CAfile client-roots.pem -untrusted client-intermediates.pem client.pem`. Check the server using `-purpose sslserver -verify_hostname api.example.test` and its corresponding files. Omit `-untrusted` and its file for direct root issuance.
2. Configure both endpoints before accepting traffic. Authorize after the handshake and before dispatch.

```python
import ssl
server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
server.load_cert_chain("server-chain.pem", "server.key")
server.load_verify_locations(cafile="client-roots.pem")
server.verify_mode = ssl.CERT_REQUIRED

client = ssl.create_default_context(cafile="server-roots.pem")
client.hostname_checks_common_name = False
client.load_cert_chain("client-chain.pem", "client.key")

def may_submit(tls):
    sans = tls.getpeercert().get("subjectAltName", ())
    return [v for k, v in sans if k == "URI"] == ["urn:service:submitter"]
```

3. Wrap each accepted socket with `server.wrap_socket(conn, server_side=True)`. For outbound connections use `client.wrap_socket(sock, server_hostname="api.example.test")`. On the submission route, deny access if `may_submit` fails. Discard client-supplied identity headers.
4. Exercise a non-mutating authorization probe behind the same policy with `curl --cacert server-roots.pem --cert client-chain.pem --key client.key -i https://api.example.test/submit-check`.
5. For each CA change distribute the combined trust bundle to all verifiers. Swap freshly loaded contexts, deploy new leaf/key pairs and confirm new serials on fresh handshakes. Drain pooled connections and expire resumable sessions before retiring old trust.

## Pitfalls

- `CERT_OPTIONAL` permits missing clients in server mode. An accepted chain alone grants no route permissions.
- Replacing PEM files leaves existing contexts and sessions unchanged. Track expiry by deployed serial. Keep private keys out of logs and probes.

## Result format

Record the identity-to-operation rule and a matrix. Expect success for the allowed client, TLS failure for absent or untrusted certificates, HTTP 403 for a trusted but unauthorized URI and client failure for a wrong server name. Repeat after old trust is removed.

## Failure cases

- If a valid client fails, check the sent intermediate chain, EKU, clock and which side emitted the alert. Restore the overlap bundle for a routine rollout mismatch.
- For suspected compromise, revoke or block affected identities, invalidate sessions and rotate keys immediately. Avoid extending trust in a compromised issuer.

## Sources

- [Python 3.12 TLS contexts and peer certificates](https://docs.python.org/3.12/library/ssl.html)
- [OpenSSL 3.0 verification purposes](https://docs.openssl.org/3.0/man1/openssl-verification-options/)
- [X.509 SAN and extended key usage, RFC 5280](https://www.rfc-editor.org/rfc/rfc5280.html)
- [TLS 1.3 authentication and resumption, RFC 8446](https://www.rfc-editor.org/rfc/rfc8446.html)
- [curl TLS options](https://curl.se/docs/manpage.html)
