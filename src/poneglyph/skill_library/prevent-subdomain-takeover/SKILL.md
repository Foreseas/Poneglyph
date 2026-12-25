---
name: prevent-subdomain-takeover
description: "Detect, confirm and prevent dangling DNS that lets an attacker claim a subdomain (CNAME to a deleted SaaS or cloud host, A/AAAA to a recycled elastic IP, NS delegation to an unclaimed nameserver, or MX to a released mail host). Covers the claimability model from EdOverflow can-i-take-over-xyz (Vulnerable / Edge case / Not vulnerable fingerprints), OWASP WSTG-CONF-10 enumeration and dig signals (NXDOMAIN, SERVFAIL, REFUSED), Azure asuid TXT and DNS alias records, AWS delete-DNS-then-TTL-then-resource order for S3 / CloudFront / Elastic Beanstalk and Route 53 dangling-delegation holds, GitHub Pages domain verification, Detectify/Frans Rosén NS-delegation research, Pauley cloud-squatting IP reuse, and impact amplifiers (Domain= cookies, OAuth redirect_uri wildcards, CSP/CORS *.example.com, postMessage origins). Python lab 24/24."
metadata:
  version: "1.0.2"
  tags: "subdomain-takeover, dangling-dns, dangling-cname, dangling-cname-record, can-i-take-over-xyz, edoverflow, s3-nosuchbucket, elastic-beanstalk, azurewebsites, asuid, azure-dns-alias, github-pages-verification, ns-delegation-takeover, cloud-squatting, elastic-ip-reuse, route53-dangling-delegation, cloudfront-cname, wstg-conf-10, dig-nxdomain, dig-servfail, subjack, nuclei-takeovers, dnsreaper, cookie-domain-scope, oauth-redirect-uri-wildcard, csp-wildcard-host, cors-subdomain-trust, postmessage-origin, cwe-350, mitre-t1584.001"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our marketing site CNAME for docs.example.com still points at an old S3 website endpoint that returns NoSuchBucket, staging.example.com CNAMEs to a deleted azurewebsites.net app, and we have a wildcard CORS allowlist for *.example.com plus Domain=.example.com session cookies. Inventory every dangling record type, decide which services are claimable today, remove or reclaim them safely, add domain-verification tokens and IaC lifecycle checks, and write probes that catch a new dangling CNAME before an attacker does."
  resources: "references/subdomain-takeover-tables.md"
---

# Prevent subdomain takeover

Use when designing or reviewing DNS and cloud hosting lifecycle, when a
scanner or bounty reports a dangling CNAME / NS / MX / A record, when
deprovisioning S3, CloudFront, Elastic Beanstalk, Azure App Service / CDN /
Front Door / Traffic Manager, GitHub Pages, Heroku, Netlify, Vercel or similar
custom-domain products, or when cookie, CORS, CSP or OAuth configs trust
`*.example.com`. Inputs are the zone file or registrar records, the inventory
of third-party hostnames those records target, how each provider verifies
domain ownership, and which app-layer trust lists include subdomains. Output
is a claimability assessment per record, the safe deprovision order, the
verification tokens and alias bindings that close the window, and tests that
fail when a new dangling pointer appears.

**Cross-skill ownership.** Exact-origin CORS allowlists and rejecting
`*.example.com` reflection are `secure-cors-configuration`; OAuth
`redirect_uri` exact-match and open redirect on the callback path are
`secure-oauth-authorization-flows` and `prevent-open-redirect`; cookie
`Domain` / `__Host-` / sibling-subdomain tossing mechanics are
`secure-session-management` and `prevent-cross-site-request-forgery`;
prioritising which dangling name to chase first in a hunt is
`security-hunt-reasoning`. This skill owns the *DNS-to-claimable-resource*
link: how a record becomes dangling, how claimability is decided, and how
lifecycle and provider verification stop the claim.

## Knowledge that changes decisions

- **Mechanism.** A subdomain takeover needs two facts at once: (1) a DNS
  record in the victim zone still points at a third-party name or address,
  and (2) the provider lets a different account bind that name or address
  without proving control of the parent zone. EdOverflow's definition and
  OWASP WSTG-CONF-10 both reduce to that pair. When either fact is false
  (the provider requires a unique TXT challenge, or the DNS record is gone)
  there is no takeover. MITRE ATT&CK maps the tactic to T1584.001
  (Compromise Infrastructure: Domains).

- **Record types have different blast radii.** CNAME to a SaaS/cloud FQDN is
  the common case. A/AAAA to a recyclable public cloud IP ("cloud squatting",
  Pauley et al. IEEE S&P 2022) lets whoever next receives the address answer
  for the name. NS delegation to an unregistered or reclaimable nameserver
  domain (Frans Rosén / Detectify, AppSec EU 2017) is rarer and worse: the
  attacker answers the whole child zone. MX to a released mail host enables
  inbox interception for that subdomain. TXT alone rarely serves content but
  matters when it is the *verification* record an attacker must not be able
  to satisfy.

- **Claimability is a property of the provider, not of the HTTP 404.**
  can-i-take-over-xyz classifies engines as Vulnerable, Edge case, or Not
  vulnerable and ships a fingerprint (body regex or `NXDOMAIN`). Examples
  that stay Vulnerable when the target is gone: AWS/S3
  (`The specified bucket does not exist`), AWS/Elastic Beanstalk
  (`NXDOMAIN` on `*.elasticbeanstalk.com`), Microsoft Azure
  (`NXDOMAIN` on `*.azurewebsites.net`, `*.cloudapp.net`,
  `*.blob.core.windows.net`, …). Examples that are Not vulnerable because
  the provider checks ownership or assigns unguessable names: AWS/ELB,
  CloudFront (distribution hostnames are AWS-assigned; alternate domain
  names additionally need a certificate the claimant cannot obtain),
  Fastly, Akamai, Okta-style TXT challenges. Edge cases (GitHub Pages,
  Heroku, Shopify, Netlify, Vercel, Wix) need a current issue thread: a
  verification feature may exist but not cover every path (unverified
  custom domain, deleted account, wildcard DNS). Always re-check the
  issue before filing; the table drifts.

- **Azure closes claimability with `asuid` and alias records.** For App
  Service custom domains, a TXT record `asuid.<subdomain>` (or `asuid` at
  the apex) holding the Domain Verification ID means no other subscription
  can validate that hostname, even if someone recreates
  `same-name.azurewebsites.net`. Alias records couple the DNS RRset
  lifecycle to Front Door, Traffic Manager, CDN endpoints or Public IPs so
  deleting the resource empties the RRset instead of leaving a dangling
  target. Defender for App Service raises dangling-DNS alerts when a site
  is deleted while a custom domain still points at it.

- **AWS guidance is delete DNS, wait TTL, then delete the resource.** For
  S3 website endpoints, Elastic Beanstalk environment hostnames and similar
  globally claimable names, AWS CIRT (2026) and Elastic Beanstalk terminate
  docs require removing the customer CNAME first, waiting for the record's
  TTL so caches stop answering, then deprovisioning. Route 53 additionally
  holds name servers of a deleted hosted zone so a new zone with the same
  name does not receive the old delegation set while parent NS records
  still point at it — but scenarios where the operator re-adds NS without
  recreating the zone, or uses a reusable delegation set without a zone,
  remain operator-owned (Route 53 "Protection from dangling delegation
  records"). CloudFront alternate domain names require a matching
  certificate in the account, which blocks casual CNAME claim even when a
  distribution ID is recycled. Prefer inventory-based detection (Config /
  Resource Graph: "does this CNAME target exist *in our accounts*?") over
  "does DNS resolve?", because a successful attacker resolve looks healthy.

- **GitHub Pages verification covers the apex and immediate subdomains.**
  A `_github-pages-challenge-<owner>` TXT record stops other users from
  publishing Pages on that domain after a repo delete or billing change.
  GitHub explicitly warns that `*.example.com` wildcards remain dangerous
  even after verification: verifying `example.com` protects
  `a.example.com` but not `b.a.example.com` under the wildcard.

- **Impact amplifiers live in the app, not in DNS.** A taken subdomain
  inherits every trust that treats "same registrable domain" as safe:
  `Set-Cookie; Domain=.example.com` (MDN / RFC 6265: Domain cookies are
  visible to the host and all subdomains), OAuth redirect URI allowlists
  that accept `https://*.example.com/...`, CSP `script-src` /
  `connect-src` / `frame-src` entries for a sibling host, CORS
  `Access-Control-Allow-Origin` reflection of any `*.example.com` Origin,
  and `postMessage` listeners that check `event.origin.endsWith(".example.com")`.
  Valid TLS on the hijacked name (ACME HTTP-01 / DNS-01 against the
  attacker-controlled host) removes the "but cookies are Secure" comfort.
  SameSite does not help when the attacker page is a subdomain of the
  cookie's Domain (same site).

- **False positives are the default for scanners.** NXDOMAIN on the
  *target* of a CNAME is interesting; NXDOMAIN on the subdomain itself
  often just means the name was never published. A provider fingerprint
  match without a claimable path (Edge case, or Not vulnerable after a
  patch) is not a finding. A CNAME into another customer-owned zone that
  still serves content is not dangling. Temporary deploys, parked
  verification TXT-only setups, and private hosted zones confuse inventory
  tools. EdOverflow and HackerOne both advise: confirm claimability on a
  resource *you* create, or stop at "dangling with Vulnerable fingerprint"
  if the program accepts that bar — never deface the index, and prefer a
  hidden-path HTML comment as PoC.

## Method

1. Inventory every public zone (registrar + Route 53 / Azure DNS / Cloud
   DNS / third-party DNS). Export CNAME, A/AAAA, NS, MX, and relevant TXT
   (`asuid`, `_github-pages-challenge-*`, ACME, vendor verify). Tie each
   target FQDN or address to an owner in the CMDB / IaC state.
2. Classify each pointer: still ours and live; ours but scheduled for
   delete; third-party with domain verification in place; third-party
   Vulnerable / Edge / Not vulnerable per can-i-take-over-xyz and the
   current issue thread; A/AAAA into a cloud IP pool without a reservation.
3. For candidates, resolve with `dig` / `dnsx` and capture status
   (NOERROR, NXDOMAIN, SERVFAIL, REFUSED), the CNAME chain, and the HTTP
   body fingerprint. Match against nuclei `http/takeovers` templates,
   dnsReaper signatures, or subjack fingerprints, then *manually* verify
   the provider still allows the claim path.
4. Remediate by preference: (a) delete the DNS record, (b) reclaim the
   resource under an owned account and attach verification, (c) move the
   name to a provider that requires TXT / alias binding. Never leave a
   "we'll fix it later" dangling Vulnerable CNAME.
5. Encode the deprovision order in runbooks and IaC: delete or unlink DNS
   → wait ≥ TTL → delete resource; put a delete-lock / deny policy on any
   resource that still has a custom domain; require `asuid` /
   `_github-pages-challenge-*` / vendor TXT before a CNAME is merged;
   prefer Azure DNS alias records and non-global S3 namespaces where
   available.
6. Shrink blast radius at the app layer: host-only cookies (`__Host-` or
   no `Domain`), exact-origin CORS and CSP, exact OAuth redirect URIs, no
   `*.example.com` in postMessage origin checks, no wildcard DNS
   (`*.example.com`) aimed at claimable SaaS.
7. Monitor continuously: Config / Defender / Security Hub rules that join
   DNS targets to account inventory; certificate-transparency and zone
   diffs for new CNAMEs; periodic nuclei/dnsReaper against the enum set.
   Alert on "CNAME target not in our inventory", not merely on resolve
   failure.

## Hunting notes (authorized targets only)

Enumerate with CT logs, Amass/Subfinder, historical DNS, then resolve
CNAME/NS/MX. High-yield dig signals: NXDOMAIN on a CNAME target, SERVFAIL
or REFUSED on a delegated NS, HTTP bodies matching Vulnerable fingerprints
(`NoSuchBucket`, `No such app`, `There isn't a GitHub Pages site here.`,
Azure NXDOMAIN on `*.azurewebsites.net`). For NS, check whether the
nameserver's own domain is registrable. For A/AAAA into AWS/GCP/Azure,
treat unowned addresses in public pools as cloud-squatting candidates.
Confirm claimability without harm: create a throwaway resource in *your*
account that would match the dangling target pattern, or stop at
fingerprint + Vulnerable status if program policy allows; serve PoC only
on a random hidden path as an HTML comment. Do not put content on `/`, do
not keep Wayback snapshots of a live PoC, and do not claim resources on
production brands without explicit program permission.

## Boundaries and failure modes

Typical failures: resource deleted before DNS; wildcard CNAME to a claimable
SaaS; relying on "CloudFront / Fastly said Not vulnerable" without checking
alternate-domain certificate rules; trusting `dig` resolve success as
"still ours"; filing Edge-case fingerprints as confirmed takeovers; leaving
`Domain=.example.com` cookies and `*.example.com` CORS/CSP/OAuth after a
marketing subdomain is retired; NS delegation left after a child hosted zone
delete; MX left after a mail SaaS cancel. Out of scope: registrar account
takeover, DNSSEC key compromise, cache poisoning, and open redirects that
do not involve a dangling DNS claim (see `prevent-open-redirect`).

Completion means every public CNAME/NS/MX/A pointing off-platform has an
owner or has been removed, Vulnerable providers have verification tokens or
are unused, deprovision runbooks delete DNS before resources and wait TTL,
app-layer trust lists do not wildcard-trust subdomains, and a recurring
inventory check fails the build or opens a ticket when a new dangling
Vulnerable pointer appears.

Read [the reference tables](references/subdomain-takeover-tables.md) for
the fingerprint status matrix, provider controls, dig signal map,
impact-amplifier checklist, false-positive guide and lab results.

## Sources

- EdOverflow, can-i-take-over-xyz (fingerprints + Vulnerable / Edge /
  Not vulnerable status) -
  https://github.com/EdOverflow/can-i-take-over-xyz
- OWASP WSTG-CONF-10 Test for Subdomain Takeover -
  https://owasp.org/www-project-web-security-testing-guide/latest/4-Web_Application_Security_Testing/02-Configuration_and_Deployment_Management_Testing/10-Test_for_Subdomain_Takeover
- Microsoft Learn, Prevent dangling DNS entries and avoid subdomain
  takeover (asuid TXT, Azure DNS alias records, Defender for App Service) -
  https://learn.microsoft.com/en-us/azure/security/fundamentals/subdomain-takeover
- Microsoft Learn, Map an existing custom DNS name to Azure App Service
  (`asuid` / `asuid.<subdomain>` TXT) -
  https://learn.microsoft.com/en-us/azure/app-service/app-service-web-tutorial-custom-domain
- AWS Security Blog, Threat tactic spotlight: Subdomain takeover (2026;
  delete DNS → wait TTL → delete resource; Config inventory detection) -
  https://aws.amazon.com/blogs/security/threat-tactic-spotlight-subdomain-takeover/
- Amazon Route 53, Protection from dangling delegation records -
  https://docs.aws.amazon.com/Route53/latest/DeveloperGuide/protection-from-dangling-dns.html
- AWS Elastic Beanstalk, Terminate an environment (delete CNAMEs; hostname
  reuse) -
  https://docs.aws.amazon.com/elasticbeanstalk/latest/dg/using-features.terminating.html
- GitHub Docs, Verifying your custom domain for GitHub Pages -
  https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages
- Frans Rosén / Detectify, DNS hijacking using cloud providers – no
  verification needed (OWASP AppSec EU 2017; NS delegation) -
  https://2017.appsec.eu/presos/Developer/DNS%20hijacking%20using%20cloud%20providers%20%E2%80%93%20no%20verification%20needed%20-%20Frans%20Rosen%20-%20OWASP_AppSec-Eu_2017.pdf
- Pauley et al., Measuring and Mitigating the Risk of IP Reuse on Public
  Clouds (IEEE S&P 2022; cloud squatting) - https://arxiv.org/abs/2204.05122
- HackerOne / EdOverflow, A Guide To Subdomain Takeovers 2.0 (2024;
  nuclei templates, safe PoC, impact amplifiers) -
  https://www.hackerone.com/blog/guide-subdomain-takeovers-20
- MDN, Set-Cookie `Domain` attribute (host vs Domain-scoped cookies) -
  https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Set-Cookie
- Tooling: subjack (https://github.com/haccer/subjack), nuclei
  `http/takeovers` templates, dnsReaper
  (https://github.com/punk-security/dnsReaper), `dig`
