# Publish DNS CAA records to restrict certificate issuers: background

## Notes
All publicly trusted CAs are required by CA/Browser Forum Baseline Requirements to check CAA records prior to certificate issuance.

## Result format
Published, verified RFC 8659 CAA records restricting TLS certificate issuance strictly to inventoried CAs without breaking renewals.

## Failure cases
- Automated cert renewal fails with `CAA record forbids issuance`: add the missing CA's exact RFC 8659 issuer domain name to the apex or specific subdomain CAA set and re-trigger renewal.
- ACME client reports `DNS problem: SERVFAIL looking up CAA`: diagnose the root cause across your authoritative DNS servers AND DNSSEC validation chain (e.g., stale DS/RRSIG or broken type-257 handling) and fix the provider/zone configuration rather than blindly disabling security controls.

## Sources (checked 2026-12-23)
- IETF RFC 8659: DNS Certification Authority Authorization (CAA) Resource Record (https://datatracker.ietf.org/doc/html/rfc8659)
- Let's Encrypt Official Documentation: Certificate Authority Authorization (CAA) (https://letsencrypt.org/docs/caa/)
