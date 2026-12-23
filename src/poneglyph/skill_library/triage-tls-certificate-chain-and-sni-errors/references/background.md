# Triage TLS certificate chain, expiry, and SNI errors: background

## Notes
For internal/private CAs in containers, install the root CA into `/usr/local/share/ca-certificates/` + `update-ca-certificates` (Debian/Ubuntu) and point language-specific bundles (`REQUESTS_CA_BUNDLE`, `NODE_EXTRA_CA_CERTS`) cleanly.

## Result format
Root-cause diagnosis (chain/SAN/expiry/SNI/trust-store) and verified `Verify return code: 0 (ok)` handshake.

## Failure cases
- Expired certificate on an automated Let's Encrypt host: check renewal timer/cron logs, port 80/DNS challenge reachability, and reload the web server after renewal.
- Cross-signed legacy chain fails on old clients: verify preferred chain settings with your CA.

## Sources (checked 2026-12-23)
- OpenSSL Documentation, `openssl-s_client(1)` (https://docs.openssl.org/3.5/man1/openssl-s_client/)
- IETF RFC 8446 (TLS 1.3) & RFC 6066 (SNI) (https://datatracker.ietf.org/doc/html/rfc8446 ; https://datatracker.ietf.org/doc/html/rfc6066)
