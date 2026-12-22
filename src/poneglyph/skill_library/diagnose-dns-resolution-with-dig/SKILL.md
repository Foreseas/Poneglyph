---
name: diagnose-dns-resolution-with-dig
description: "use this when a domain fails to resolve, points to an old IP after migration, breaks TLS validation or misses SPF/DKIM email records and you need clean authoritative checks with dig. Not for managing DNS registrar billing or BGP routing tables."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, dns, networking, debugging, sysadmin"
  example-task: "Verify whether a new CNAME and TXT record propagated to authoritative nameservers and why one local resolver still returns the old IP."
---
# Diagnose DNS resolution with dig

## When to use / not
- Use for web deployments, TLS/ACME validation failures, email authentication (SPF/DKIM/DMARC/MX) and split-horizon DNS debugging.
- Not for modifying registrar glue records or intercepting network packets.

## Steps
1. Inspect headers, status and authority sections (not only `+short`) using `dig +noall +comments +answer +authority example.com A` (or `AAAA`/`CNAME`/`MX`/`TXT`) so you can distinguish referrals from empty `NODATA` answers (note: CNAME cannot coexist with other records at the zone apex).
2. For public domains, compare your local/ISP resolver against public resolvers (e.g. `@1.1.1.1` or `@8.8.8.8`) to separate local caching from global DNS changes—keep private/internal split-horizon DNS names off public resolvers.
3. Ask the domain's authoritative nameservers directly: first find them with dig +short example.com NS, then query dig @ns1.example.net example.com A +norecurse to read true TTLs and uncached answers.
4. Check response status codes carefully: NOERROR (exists; check empty ANSWER = NODATA), NXDOMAIN (name does not exist), SERVFAIL (often DNSSEC signature mismatch or dead authoritative NS), REFUSED.
5. Run dig +trace example.com when delegation or DS/DNSSEC chain breaks occur, and check negative-cache / old TTL values to know realistic propagation wait time.

## Pitfalls
- Blaming DNS propagation when a browser or OS holds its own cache, or forgetting that SERVFAIL often indicates broken DNSSEC rather than a missing A record.
- Putting a full trailing dot carelessly or mixing relative/FQDN hostnames in zone files (creating example.com.example.com).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
