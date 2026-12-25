# Open redirect tables

## Lab probes (Python 3.13.5)

The author's own script, not part of this library: **26/26 passed**.

| # | Probe | Mechanism under test | Result |
| --- | --- | --- | --- |
| 1 | naive `Location` = `https://evil…` | CWE-601 echo | **redirects** evil |
| 2 | naive `//evil…` | protocol-relative | **redirects** |
| 3 | `urlsplit("//evil")` | netloc set, empty scheme | host=`evil.example` |
| 4 | `https://app…@evil…` | userinfo | hostname=`evil` |
| 5 | `startswith("https://app…")` on userinfo URL | prefix check | **false allow** |
| 6 | `startswith` on `app….evil…` | suffix host | **false allow** |
| 7 | `contains("app.example.com")` in path | substring | **false allow** |
| 8 | strip `http(s)://` only | misses `//evil` | **assumed relative** |
| 9 | `evil\@app…` raw vs `\`→`/` | parser differential | host flips |
| 10 | browser-effective host after `\`→`/` | WHATWG-ish | **evil** |
| 11 | `javascript:alert(1)` | scheme | scheme=`javascript` |
| 12 | `is_local_url("///…")` | Chrome absolute | **rejects** |
| 13 | opaque ID `dash` | Access Reference Map | **hit** `/dashboard` |
| 14 | opaque ID = evil URL string | map miss | **default** `/` |
| 15 | local `/dashboard` | IsLocalUrl shape | **accepts** |
| 16 | local `//evil` | authority | **rejects** |
| 17 | local absolute https | authority | **rejects** |
| 18 | local backslash form | `\` ban | **rejects** |
| 19 | allowlist `https://app…/ok` | exact host | **accepts** (rebuilt) |
| 20 | allowlist evil host | exact host | **rejects** |
| 21 | allowlist userinfo bait | `@` ban | **rejects** |
| 22 | allowlist `//evil` | protocol-relative | **rejects** |
| 23 | allowlist `javascript:` | scheme ban | **rejects** |
| 24 | allowlist backslash bait | dual-check | **rejects** |
| 25 | allowlist `/settings` | relative path | **accepts** |
| 26 | allowlist suffix host | exact host | **rejects** |

## Control sketch

| Situation | Prefer | Avoid |
| --- | --- | --- |
| Post-login return | Opaque ID or `IsLocalUrl` / path-only | `Redirect(returnUrl)` raw |
| Fixed external partner | Exact host allowlist + reconstruct URL | `startsWith(partner)` |
| Small destination set | Server map ID → URL | Accept full URL from client |
| Framework | `LocalRedirect`, Django dual-check helper | Hand-rolled string checks |
| DOM / meta | Same validator; block `javascript:` | `location = params.next` |
| Auth / OAuth hosts | No open redirector on AS or cookie domain; OAuth skill for `redirect_uri` | Shared `/redirect?url=` on login host |

## Bypass catalog (test these)

| Bypass | Why it works |
| --- | --- |
| `https://evil.example/` | Absolute external |
| `//evil.example/` | Protocol-relative; empty scheme + netloc |
| `https://trusted@evil.example/` | Userinfo; prefix match sees trusted |
| `https://trusted.evil.example/` | Suffix / subdomain confusion |
| `https://evil.example/trusted` | Path or contains() embed |
| `https://evil.example\@trusted/` | Backslash differential (server vs browser) |
| `/\evil.example` or `\\evil.example` | Backslash authority forms |
| `///evil.example/` | Triple-slash absolute (Chrome) |
| `javascript:alert(1)` | DOM sink → script (PortSwigger) |
| `%2f%2fevil.example/` | Encoding before validation |
| `https://trusted.com%00.evil` / Unicode line separators | Normalization / regex `$` bypasses (PortSwigger cheat sheet) |

## Primary sources

- CWE-601 — https://cwe.mitre.org/data/definitions/601.html
- OWASP Unvalidated Redirects and Forwards Cheat Sheet —
  https://cheatsheetseries.owasp.org/cheatsheets/Unvalidated_Redirects_and_Forwards_Cheat_Sheet.html
- OWASP Open Redirect — https://owasp.org/www-community/attacks/open_redirect
- PortSwigger DOM-based open redirection —
  https://portswigger.net/kb/issues/00500110_open-redirection-dom-based
- PortSwigger URL Validation Bypass Cheat Sheet —
  https://portswigger.net/research/introducing-the-url-validation-bypass-cheat-sheet
- Microsoft: Prevent open redirects in ASP.NET Core —
  https://learn.microsoft.com/en-us/aspnet/core/security/preventing-open-redirects
- Django `django/utils/http.py` (`url_has_allowed_host_and_scheme`)
- Sonar URL parsing differentials —
  https://www.sonarsource.com/blog/security-implications-of-url-parsing-differentials/
- RFC 3986 — https://www.rfc-editor.org/rfc/rfc3986

## Sibling boundaries

| Concern | Skill |
| --- | --- |
| App redirects / forwards / login `next` | **this skill** |
| OAuth/OIDC AS `redirect_uri`, PKCE, open redirectors on AS | `secure-oauth-authorization-flows` |
| CORS `Origin` reflection | `secure-cors-configuration` |
| Server-side fetch of attacker URL | `prevent-server-side-request-forgery` |
| `javascript:` as XSS | `prevent-cross-site-scripting` |
| Forward into privileged handler without authz | `enforce-object-level-authorization` |
