# Verify webhook TLS and mTLS client certificates in reverse proxies: background

## Notes
Terminating mTLS at the reverse proxy keeps crypto fast and centralized, provided forwarded identity headers are strictly overwritten and specific cert identities are allowlisted.

## Result format
A hardened Nginx/Envoy mTLS proxy configuration with header-spoof prevention, identity allowlisting, and `curl` verification commands.

## Failure cases
- Client gets `400 No required SSL certificate was sent`: confirm the client sends the full leaf + intermediate chain and that the proxy's `ssl_client_certificate` bundle contains the issuing CA.
- Revoked client certificate still authenticates: configure `ssl_crl` (Certificate Revocation List) or short-lived automated certificates (e.g. 24h–7d via SPIFFE/step-ca) plus SHA-256 leaf fingerprint denylisting computed from the verified certificate.

## Sources (checked 2026-12-23)
- Nginx Official Docs: ngx_http_ssl_module (`ssl_verify_client` & `$ssl_client_verify`) (https://nginx.org/en/docs/http/ngx_http_ssl_module.html)
- IETF RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3 — Client Authentication (https://datatracker.ietf.org/doc/html/rfc8446)
