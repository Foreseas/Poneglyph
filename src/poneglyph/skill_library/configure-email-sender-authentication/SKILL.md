---
name: configure-email-sender-authentication
description: "Use this when an app or company domain sends mail through providers (transactional service, newsletter tool, office suite) and mail lands in spam, gets rejected, or SPF, DKIM or DMARC must be set up or tightened. Covers one SPF record and the 10-lookup limit, envelope vs header From, DKIM on your own domain, DMARC alignment and staged policy with reports, bulk-sender rules of large mailbox providers (one-click unsubscribe, spam-rate ceiling), subdomain separation, and how to verify with Authentication-Results."
metadata:
  version: "0.1.0"
  tags: "email, deliverability, spf, dkim, dmarc, alignment, return-path, envelope-from, bulk-sender, one-click-unsubscribe, rfc-8058, list-unsubscribe, spam, dns-txt, esp, transactional-email, newsletter"
  requires: "code-reading"
  example-task: "We send password resets through one email API and newsletters through another tool from our main domain, staff mail is on an office suite, our DNS has two SPF records and big mailbox providers now reject or spam our mail; design SPF, DKIM and DMARC."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 16/20 without"
  sources: "RFC 7208 SPF, RFC 6376 DKIM, RFC 9989 DMARC (obsoletes RFC 7489), RFC 8058 one-click unsubscribe, Google email sender guidelines (2024 bulk sender rules), Yahoo sender requirements, Microsoft high-volume sender announcement (2025)"
  not-checked: "status of the DMARC revision (DMARCbis) as a published RFC; provider-specific thresholds after 2025"
---

# Configure email sender authentication

Inputs: every system that sends as the domain (with its envelope sender and
DKIM domain), volumes per day to large mailbox providers, current DNS records,
and which mail is transactional vs marketing. Output: SPF, DKIM and DMARC
records, a rollout schedule, and verification evidence.

## How the checks connect

| Check | Authenticates | Passes DMARC only if |
| --- | --- | --- |
| SPF | envelope sender (Return-Path / MAIL FROM) host IP | that domain aligns with the header From domain |
| DKIM | signing domain `d=` | `d=` aligns with the header From domain |
| DMARC | header From (what users see) | SPF or DKIM passes AND aligns (relaxed: same organizational domain) |

A provider that uses its own bounce domain and signs with its own `d=` passes
SPF and DKIM for itself but fails DMARC for you. Configure a custom
return-path (bounce subdomain) and DKIM keys on your domain at every provider.

## Rules

- Exactly one SPF TXT record per name (`v=spf1 ... ~all` or `-all`); two records are a permanent error. At most 10 DNS-querying terms (`include`, `a`, `mx`, `ptr`, `exists`, `redirect`, nested includes count); exceeding it is a permanent error. Put providers on subdomains instead of flattening by hand.
- SPF breaks on forwarding; DKIM survives it unless the message is modified. Rely on aligned DKIM for every stream.
- DKIM: 2048-bit RSA keys, one selector per provider, rotate by publishing a new selector before switching. Long TXT values are split into 255-character strings within one record.
- DMARC rollout: `p=none; rua=mailto:...` until reports show every legitimate source aligned, then `p=quarantine`, then `p=reject` only after testing indirect mail (mailing lists, forwarding: RFC 9989 advises receivers not to reject solely on `p=reject`, and domains whose users post to lists often stay at quarantine). Publish `v=DMARC1` as the first tag or receivers ignore the record, and authorize external `rua` domains. Set `sp=` for subdomains deliberately. Read the aggregate reports with a parser, not by eye.
- Separate streams: e.g. `mail.example.com` for transactional, `news.example.com` for marketing, so a newsletter complaint spike does not sink password resets.
- Bulk senders (Google and Yahoo since February 2024, Microsoft consumer mail since May 2025; Google counts 5,000+ messages a day to Gmail accounts, each provider defines its own threshold, so apply the rules to any volume): SPF and DKIM and a DMARC record (at least `p=none`) with alignment, valid forward and reverse DNS, TLS, one-click unsubscribe for marketing (`List-Unsubscribe` with an HTTPS URL plus `List-Unsubscribe-Post: List-Unsubscribe=One-Click`, both headers covered by the DKIM signature, an opaque per-recipient token, and a POST endpoint that completes without redirects; RFC 8058) honored within two days, and a user-reported spam rate kept below 0.3 percent (aim under 0.1).
- BIMI logos require DMARC at quarantine or reject; whether a mark certificate is also required depends on the receiving provider, so check each target's BIMI page.

## Verify

```sh
dig +short TXT example.com | grep spf1          # exactly one line
dig +short TXT selector1._domainkey.mail.example.com
dig +short TXT _dmarc.example.com
```

- Send a real message per stream to a test mailbox and read `Authentication-Results`: `spf=pass` with `smtp.mailfrom` on your domain, `dkim=pass` with `header.d=` your domain, `dmarc=pass`.
- Check the postmaster dashboards of the large providers for spam rate and authentication.

## Pitfalls

- Adding every provider's include to one record and silently passing 10 lookups.
- Moving to `p=reject` before a forgotten sender (invoicing tool, CRM) is aligned.
- Marketing mail without unsubscribe headers sent from the transactional domain.
