# Subdomain takeover tables

Reference data for prevent-subdomain-takeover. Fingerprint strings and status
labels are quoted from EdOverflow can-i-take-over-xyz (README table /
`fingerprints.json`) at time of writing; re-check the linked issue before
treating a service as claimable. Lab numbers refer to
the author's own Python 3 script (24/24 passing), which is not part of this
library.

## Fingerprint status matrix (selected engines)

| Engine | Status | Target / domains | Fingerprint (body or DNS) | Notes |
| --- | --- | --- | --- | --- |
| AWS/S3 | Vulnerable | `s3.amazonaws.com`, `s3-website-*.amazonaws.com` | `The specified bucket does not exist` | Global bucket namespace; account-regional namespaces (2026) are out of scope for new buckets only |
| AWS/Elastic Beanstalk | Vulnerable | `elasticbeanstalk.com` | `NXDOMAIN` | Environment hostname globally claimable after terminate |
| AWS/Load Balancer (ELB) | Not vulnerable | `elb.amazonaws.com` | `NXDOMAIN` | Cannot choose the ELB DNS name |
| CloudFront | Not vulnerable | `cloudfront.net` | (certificate / assignment) | Distribution hostnames AWS-assigned; alternate domain needs a cert you control |
| Microsoft Azure (App Service, cloudapp, blob, …) | Vulnerable | `azurewebsites.net`, `cloudapp.net`, `blob.core.windows.net`, `azureedge.net`, `azurefd.net`, … | `NXDOMAIN` | Mitigate with `asuid` TXT + alias records |
| GitHub Pages | Edge case | `github.io` | `There isn't a GitHub Pages site here.` | Verify domain with `_github-pages-challenge-*` TXT; wildcards still risky |
| Heroku | Edge case | `herokuapp.com` | `No such app` | Check current issue thread |
| Fastly | Not vulnerable | | `Fastly error: unknown domain:` | Service-side block |
| Okta-style TXT challenge | Not vulnerable (pattern) | vendor-specific | n/a | Unique TXT required before bind — model for secure SaaS |
| Bitbucket | Vulnerable | `bitbucket.io` | `Repository not found` | |
| Surge.sh | Vulnerable | `na-west1.surge.sh` | `project not found` | |
| Pantheon | Vulnerable | | `404 error unknown site!` | |
| Shopify / Netlify / Vercel / Wix | Edge case | vendor | vendor 404 strings | Often need account state + paid plan; confirm issue |

Full table: https://github.com/EdOverflow/can-i-take-over-xyz

## Provider preventive controls

| Provider | Control | What it stops | Source |
| --- | --- | --- | --- |
| Azure App Service | TXT `asuid` / `asuid.<subdomain>` = Domain Verification ID | Other subscriptions validating the custom hostname | Microsoft Learn custom domain + subdomain-takeover docs |
| Azure DNS | Alias records to Front Door / Traffic Manager / CDN / Public IP | Dangling target after resource delete (RRset empties) | Microsoft Learn alias records |
| Microsoft Defender for App Service | Dangling DNS alerts | Missed cleanup after App Service delete | Azure blog / Defender docs |
| AWS (SOP) | Delete customer CNAME → wait TTL → delete resource | Claim window while caches still answer | AWS Security Blog 2026 |
| AWS Route 53 | Hold on deleted hosted-zone name servers | New zone reusing old delegation set while parent NS still point at it | Route 53 dangling-delegation docs |
| AWS CloudFront | Alternate domain name requires matching ACM cert in-account | Casual CNAME claim without cert control | CloudFront domain security |
| AWS S3 | Account-regional bucket namespaces (new buckets) | Cross-account reclaim of deleted global names | AWS Security Blog 2026 |
| GitHub Pages | `_github-pages-challenge-<owner>` TXT verification | Other users publishing Pages on the domain after unlink | GitHub Docs |
| Generic SaaS (Okta pattern) | Per-bind random TXT challenge | Claiming a dangling CNAME without DNS write access | HackerOne Guide 2.0 |

## dig / DNS signal map (WSTG-CONF-10)

| Signal | Where | Meaning for takeover hunt |
| --- | --- | --- |
| NXDOMAIN | CNAME *target* | Target name gone — check if provider lets anyone recreate it |
| NXDOMAIN | Queried subdomain itself | Often just unpublished; inspect parent for CNAME/NS that still exists |
| SERVFAIL / REFUSED | Delegated NS | Nameserver not authoritative — suspect expired NS domain or dangling cloud DNS zone |
| NOERROR + empty | A/AAAA | Name exists but no address — follow CNAME chain or check TXT-only verify setup |
| CNAME chain | any | Walk to apex; any claimable hop is enough |
| HTTP fingerprint | GET `/` | Match can-i-take-over-xyz / nuclei takeovers; then confirm claim path |

## Impact amplifiers (app layer)

| Trust surface | Dangerous pattern | Safer pattern | Related skill |
| --- | --- | --- | --- |
| Cookies | `Set-Cookie: sid=…; Domain=.example.com` | Host-only / `__Host-sid` | `secure-session-management` |
| CORS | Reflect any `Origin` matching `*.example.com` | Exact allow-list of origins | `secure-cors-configuration` |
| CSP | `script-src https://cdn.example.com https://*.example.com` | Exact hosts, no sibling wildcards you do not control | (CSP in XSS skill) |
| OAuth | `redirect_uri` allow `https://*.example.com/callback` | Exact redirect URIs | `secure-oauth-authorization-flows` |
| postMessage | `event.origin.endsWith(".example.com")` | Exact origin equality | — |
| Wildcard DNS | `*.example.com CNAME claimable-saas` | Explicit names only; GitHub warns verification does not cover nested labels under wildcards | this skill |

## False positives and non-findings

| Observation | Why it is not (yet) a takeover | Next check |
| --- | --- | --- |
| Provider fingerprint matches, status Not vulnerable | Service blocks claim or assigns unguessable names | Stop, or watch for bypass issues |
| Edge case fingerprint | May need deleted billing state, paid plan, or unverified path | Reproduce claim on your own throwaway domain |
| CNAME to another *live* customer resource | Not dangling | Ownership / shared-tenancy question, different class |
| NXDOMAIN on subdomain with no parent CNAME | Name never published | Drop |
| Resolve succeeds to unexpected content | Possible *completed* takeover or shared IP | Inventory: is the answering resource in *our* accounts? |
| Private hosted zone / internal DNS | Not on the public attack path for that name | Scope carefully |

## Attack → test map

| Claim / failure | Test that fails on the bug | Lab |
| --- | --- | --- |
| CNAME + Vulnerable fingerprint + unclaimed | classifier returns `dangling_claimable` | 01–02 |
| S3 fingerprint metadata | engine/status match | 03 |
| S3 CNAME without claim signal | `provider_fingerprint_no_signal` | 04 |
| CNAME + Not vulnerable fingerprint | classifier returns `not_claimable` | 05–06 |
| CNAME + Edge case | classifier returns `edge_needs_manual` | 07 |
| NXDOMAIN target for Azure/EB pattern | classified claimable | 08–09 |
| Live owned target | `owned_live` | 10 |
| NS to registrable nameserver domain | `ns_delegation_claimable` | 11–12 |
| A record into recycled cloud IP pool without reservation | `a_record_cloud_squatting_risk` | 13–14 |
| Deprovision order resource-before-DNS | window detector flags gap | 15–16 |
| Deprovision DNS→TTL→resource | window closed | 17 |
| Missing `asuid` on Azure custom domain | prevention check fails | 18 |
| Present `asuid` blocks foreign validation | prevention check passes | 19 |
| Missing GitHub Pages challenge TXT | prevention check fails | 20 |
| `Domain=.example.com` cookie + takeover | blast-radius flag | 21 |
| Host-only / `__Host-` cookie | no blast-radius flag | 22 |
| CORS/CSP/OAuth/postMessage `*.example.com` trust | blast-radius flags | 23 |
| Exact-origin allow-lists | clean | 24 |

## Lab results

24/24 PASS (dangling-record classifier over sample zone + fingerprint table, NS/A-record paths, deprovision window, asuid/GitHub verify gates, wildcard-trust blast radius).
