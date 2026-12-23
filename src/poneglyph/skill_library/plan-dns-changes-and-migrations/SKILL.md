---
name: plan-dns-changes-and-migrations
description: "Use this when migrating a domain, switching DNS providers, moving traffic to new IPs or load balancers, or setting up records. Covers lowering TTLs in advance, CNAME at apex alternatives (ALIAS/ANAME/CNAME flattening), negative caching TTL from SOA, DNSSEC during provider moves, CAA records, and verifying with dig against authoritative servers."
metadata:
  version: "1.0.1"
  tags: "dns, dns-migration, ttl, cname-apex, dnssec, caa, dig"
  example-task: "We are moving example.com to a new load balancer and DNS provider next week. Plan the cutover with minimal downtime."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Plan dns changes and migrations

## Decision table

| Situation | Do |
| --- | --- |
| Planned IP change | lower TTL to 60-300s at least one old TTL before the change, raise after |
| Apex pointing to a hostname | provider ALIAS/ANAME or CNAME flattening; CNAME at apex is invalid |
| Changing provider with DNSSEC | add new DS/keys first or disable DNSSEC long enough before, never switch NS with mismatched DS |
| Certificate issuance restrictions | CAA records for the CAs you use |

## Commands and code

```bash
dig +short NS example.com
dig @ns1.newprovider.net example.com A +norecurse   # authoritative answer
dig example.com SOA +noall +answer   # negative caching TTL = min(SOA record TTL, last field MINIMUM)
dig +dnssec example.com DS @a.gtld-servers.net
dig example.com CAA +short
```

## Pitfalls

- Resolvers cache the old record for the old TTL; lowering it at cutover time is too late.
- NS changes at the registrar have their own TTL (often 48h at the TLD); keep both providers serving identical zones during the overlap.
- A missing record cached as NXDOMAIN lasts for the SOA minimum TTL; create records before announcing them.
- Some clients (JVM, long-lived connections) ignore DNS TTLs; keep the old target alive for a while.
