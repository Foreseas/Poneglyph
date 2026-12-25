# CORS configuration tables

## Lab probes (Python 3.13.5)

The author's own script, not part of this library: **22/22 passed**.

| # | Probe | Mechanism under test | Result |
| --- | --- | --- | --- |
| 1 | Reflect Origin + ACAC | Kettle critical pattern | attacker Origin **exposed** |
| 2 | `endsWith("advisor.com")` | suffix match | `definitelynotadvisor.com` **allowed** |
| 3 | `startsWith("https://btc.net")` | prefix match | `btc.net.evil.net` **allowed** |
| 4 | `re.search(example.com)` | unanchored regex | `evil.example.com.attacker.tld` **allowed** |
| 5 | `Origin: null` + ACAC | sandboxed iframe | **exposed** |
| 6 | `ACAO: *` + ACAC | Fetch credentials rule | browser **refuses** |
| 7 | exact allowlist partner | set membership | **accepts** + Vary |
| 8 | exact allowlist evil | set membership | **no ACAO** |
| 9 | allowlist + `null` | ban null | **no ACAO** |
| 10 | allowlist + suffix lookalike | exact vs suffix | **rejects** |
| 11 | allowlist + prefix lookalike | exact vs prefix | **rejects** |
| 12 | `https://app.example.com:8443` | port in origin | **accepts** |
| 13 | wrong port `:9999` | port exactness | **rejects** |
| 14 | cached reject, no Vary | cache variance | allowed origin **broken** |
| 15 | allowlist success Vary | Vary contract | Vary **set** |
| 16 | allowlist reject Vary | Vary on deny | Vary **set** |
| 17 | `ACAO: *` no credentials | public resource | **allows** read |
| 18 | `*` with credentials mode | Fetch rule | **refuses** |
| 19 | PNA without ACAPN | private target | **blocked** |
| 20 | PNA with ACAPN true | private target | **allowed** |
| 21 | trailing-slash origin string | serialization | **rejects** |
| 22 | uppercase host vs allowlist | host case | **rejects** |

## Control sketch

| Situation | Prefer | Avoid |
| --- | --- | --- |
| SPA + cookie API | Exact origin allowlist + ACAC + `Vary: Origin` | Reflect `Origin`; `ACAO: *` + ACAC |
| Public CDN asset / open API | `ACAO: *`, no ACAC | ACAC on public `*` |
| Multiple partner origins | Serialized-origin set equality | `*.example.com` header (invalid); suffix/prefix |
| Local file / PDF viewer needs CORS | Separate non-credentialed endpoint | `ACAO: null` + ACAC on the session API |
| Shared cache / CDN in front | `Vary: Origin` on allow **and** deny | ACAO only on 200 success paths |
| Browser → router / localhost API | PNA preflight + allowlisted Origin + ACAPN | Global `ACAPN: true` |
| Architecture alternative | Same-origin BFF; bearer token without cookies | Credentialed CORS to many wild subdomains |

## Bypass catalog (test these)

| Bypass | Why it works |
| --- | --- |
| Any `Origin` reflected + ACAC | Attacker site reads victim responses |
| `https://evil.trusted.com` with suffix `trusted.com` | ends-with / contains |
| `https://trusted.com.evil.tld` with prefix `https://trusted.com` | starts-with |
| `https://trusted.com.evil.tld` with loose regex | unanchored `search` |
| `Origin: null` + ACAC | Sandboxed iframe |
| Subdomain takeover of an allowlisted host | XSS/takeover inherits CORS trust |
| Missing `Vary: Origin` | Cache serves wrong ACAO posture |
| `ACAPN: true` for all Origins | Public page probes private network |

## Primary sources

- Fetch Standard CORS protocol — https://fetch.spec.whatwg.org/#http-cors-protocol
- Kettle / PortSwigger: Exploiting CORS misconfigurations (2016) —
  https://portswigger.net/research/exploiting-cors-misconfigurations-for-bitcoins-and-bounties
- PortSwigger Academy: CORS — https://portswigger.net/web-security/cors
- MDN CORS — https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS
- CodeQL js/cors-misconfiguration-for-credentials —
  https://codeql.github.com/codeql-query-help/javascript/js-cors-misconfiguration-for-credentials/
- CWE-942 — https://cwe.mitre.org/data/definitions/942.html
- WICG Private Network Access — https://wicg.github.io/private-network-access/
- expressjs/cors PR #403 (Vary on reject) — https://github.com/expressjs/cors/pull/403

## Sibling boundaries

| Concern | Skill |
| --- | --- |
| CORS ACAO/ACAC/Vary/PNA policy | **this skill** |
| Cross-site state change without reading response | `prevent-cross-site-request-forgery` |
| Cache keying, WCD, unkeyed headers | `prevent-web-cache-poisoning-and-deception` |
| OAuth redirect_uri / open redirector on AS | `secure-oauth-authorization-flows` |
| Server-side fetch of attacker URL | `prevent-server-side-request-forgery` |
