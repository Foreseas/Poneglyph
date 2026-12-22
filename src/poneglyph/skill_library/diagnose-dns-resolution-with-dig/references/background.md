# Diagnose DNS resolution with dig: background

## Notes
Checking authoritative NS directly gives instant ground truth before waiting hours for cached recursive resolvers to expire.

## Result format
Queries run, status code, TTLs, authoritative vs recursive IP/TXT comparison, DNSSEC flag (ad) and remediation step.

## Failure cases
- dig works fine yet curl/apps fail to resolve: check /etc/hosts, /etc/nsswitch.conf, systemd-resolved/mDNS quirks or IPv6-only AAAA mismatch.
- SERVFAIL only on validating resolvers (8.8.8.8/1.1.1.1) while +cd succeeds: broken DNSSEC DS/RRSIG chain—fix key rollover or DS record at registrar.

## Sources (checked 2026-12-22)
- ISC BIND dig(1) manual documentation (bind9.readthedocs.io)
- DNSViz DNSSEC and delegation troubleshooting reference (dnsviz.net)
