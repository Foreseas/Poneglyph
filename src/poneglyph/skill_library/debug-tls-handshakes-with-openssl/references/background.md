# Debug TLS handshakes with openssl: background

## Notes
Browsers may fetch missing intermediates (AIA); CLI tools and many libraries do not.

## Result format
Host, verify code, chain list, SAN match, protocol, fix.

## Failure cases
- Works from home but not office: TLS-inspecting proxy; compare issuer.
- Handshake alert 40 (`handshake_failure`): can stem from cipher/protocol mismatch, missing SNI, rejected ALPN, incompatible signature algorithms/curves, or required mTLS client cert—inspect `-msg` / server logs alongside cipher lists.

## Sources (checked 2026-12-21)
- OpenSSL s_client manual (docs.openssl.org)
- RFC 8446, TLS 1.3 (rfc-editor.org)
