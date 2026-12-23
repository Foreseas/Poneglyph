---
name: publish-dns-caa-records-to-restrict-certificate-issuers
description: "use this when hardening a domain's TLS security by publishing RFC 8659 DNS Certification Authority Authorization (`CAA`) records so only your chosen Certificate Authorities (e.g., Let's Encrypt, DigiCert) are permitted to issue standard or wildcard certificates. Not for private internal PKI CAs."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, dns, tls, certificates, caa"
  example-task: "Publish `0 issue 'letsencrypt.org'`, `0 issuewild ';'`, and `0 iodef 'mailto:secops@example.com'` at the apex domain and verify propagation with `dig CAA`."
---
# Publish DNS CAA records to restrict certificate issuers

## When to use / not
- Use on every production public domain to reduce the blast radius of mis-issuance across hundreds of trusted public CAs.
- Never publish restrictive CAA records without first inventorying ALL CAs currently used by every subdomain, CDN (Cloudflare/Fastly/CloudFront), and SaaS custom-domain integration—CAA inherits downward and can silently break automated renewals!

## Steps
1. **Inventory EVERY active CA across your apex domain and all subdomains first:** query Certificate Transparency logs (e.g., `crt.sh`) for `%.example.com` and check CDNs/load balancers (AWS ACM `amazon.com`, Google Trust Services `pki.goog`, Let's Encrypt `letsencrypt.org`, DigiCert `digicert.com`).
2. **Draft exact RFC 8659 CAA records with `issue`, `issuewild`, and `iodef`:** at the apex, list one `0 issue "<ca-domain>"` per authorized CA, explicitly block wildcards if unused (`0 issuewild ";"`) or list wildcard-allowed CAs, and add `0 iodef "mailto:security@example.com"` for violation reports.
3. **Understand RFC 8659 inheritance, CNAME rules, and subdomain overrides:** never place a CAA record at the same owner name as a `CNAME` (DNS forbids coexisting records with a CNAME); per RFC 8659, CAs follow any CNAME target first and otherwise walk up parent labels until finding the first CAA set—publish a dedicated CAA set on a non-CNAME subdomain (e.g., `app.example.com`) to override the apex.
4. **Verify authoritative DNS servers handle CAA queries cleanly across every relevant name:** test the apex, target subdomains, and any CNAME targets with `dig +short CAA <name>` and `dig +trace CAA <name>` to confirm zero `SERVFAIL` responses.
5. **Test an automated renewal (or Let's Encrypt staging issuance) after publishing:** confirm your ACME/CDN certificate renewal succeeds cleanly with the new CAA policy in place.

## Pitfalls
- Publishing `0 issue "letsencrypt.org"` at the apex and accidentally breaking automated AWS ACM or Cloudflare Universal SSL renewals on subdomains.
- Forgetting `0 issuewild ";"` when you want to prohibit wildcard certificates—if `issuewild` is absent, any CA listed in `issue` is ALSO allowed to issue wildcards.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
