# Cross-site request forgery tables

Measured or quoted values behind the skill. Local results are from Go
1.25.0 and 1.25.1 (`net/http.CrossOriginProtection` driven with
`httptest`, Host `app.example.com` unless noted) and Python 3.13 (token and
Origin-comparison models), October 2026, on a shared VM. Pass/fail results
are the finding; they say nothing about other versions.

## Go CrossOriginProtection decisions (both 1.25.0 and 1.25.1)

| Request | Sec-Fetch-Site | Origin | Status |
| --- | --- | --- | --- |
| GET | cross-site | `https://evil.test` | 200 (safe method) |
| POST | same-origin | `https://app.example.com` | 200 |
| POST | none (bookmark, typed URL) | absent | 200 |
| POST | same-site | `https://blog.example.com` | 403 |
| POST | cross-site | `https://evil.test` | 403 |
| DELETE | cross-site | `https://evil.test` | 403 |
| POST | absent | `https://app.example.com` | 200 (Origin host = Host) |
| POST | absent | `http://app.example.com` | 200 (old-browser HTTP to HTTPS gap; HSTS) |
| POST | absent | `https://evil.test` | 403 |
| POST | absent | `null` | 403 |
| POST | absent | `https://app.example.com:8443` | 403 (port is part of host) |
| POST | absent | absent | 200 (not a modern browser) |
| POST, Host `backend:8080` behind proxy | absent | `https://app.example.com` | 403 (false positive; add trusted origin) |
| POST, trusted `https://partner.test` | cross-site | `https://partner.test` | 200 |
| POST, trusted `https://partner.test` | cross-site | `http://partner.test` | 403 |
| `AddTrustedOrigin("partner.test")` | | | error (full origin required) |

## Bypass pattern CVE-2025-47910

Mux has handlers for `/hello` and `/hello/`; bypass pattern `/hello/`;
cross-site POST.

| Path | Go 1.25.0 | Go 1.25.1 |
| --- | --- | --- |
| `/hello/` | 200 (intended) | 200 |
| `/hello` | 200 (unintended bypass) | 403 |

## Double-submit tokens under cookie tossing

Attacker logs in as himself, gets a valid token, plants it as the CSRF
cookie in the victim's browser from a sibling subdomain and submits the
same value in the form; the victim's session cookie rides along.

| Token design | Forged request accepted |
| --- | --- |
| Naive double submit (random cookie = field) | yes |
| Signed double submit, signature over random value only | yes |
| HMAC over session id and random value | no |

Cookie Crumbles (USENIX Security 2023): 6 of 6 frameworks with double
submit vulnerable to post-login token fixation, 0 used `__Host-`; 7 of 12
synchronizer implementations vulnerable to pre-login token fixation; 3
frameworks with session fixation; 9 of 13 frameworks affected overall;
12 CVEs and 27 disclosures.

## Origin comparison against `https://example.com`

| Origin header | `startswith` | substring | host suffix | exact |
| --- | --- | --- | --- | --- |
| `https://example.com` | allow | allow | allow | allow |
| `https://example.com.attacker.test` | allow | allow | deny | deny |
| `https://evilexample.com` | deny | allow | allow | deny |
| `http://example.com` | deny | allow | allow | deny |
| `https://example.com:8443` | allow | allow | allow | deny |
| `https://attacker.test/?example.com` | deny | allow | deny | deny |
| `null` | deny | deny | deny | deny |

## Simple requests that need no preflight

| Vector | Body or effect | Lenient server | Strict server |
| --- | --- | --- | --- |
| `<form enctype="text/plain">`, name `{"to":"attacker","amount":1000,"pad":"`, value `"}` | `{"to":"attacker","amount":1000,"pad":"="}`, valid JSON | 200 (parsed) | 415 (requires `application/json`) |
| `<form method="post">` with `_method=DELETE` | router sees DELETE when override is honored | DELETE handler runs | override disabled or CSRF rule applied first |

## SameSite measurements quoted

| Source | Value |
| --- | --- |
| Khodayari and Pellegrino, S&P 2022, Alexa top 500K (March 2021) | 18.9% explicit SameSite policy, 80.7% none (browser default) |
| same | explicit None: 3.7% overall, 8.1% of top 10K, 18% of top 1K |
| same | Lax-by-default broke about 19% of affected cross-site functionalities |
| Chromium SameSite FAQ | cookies without attribute: Lax, but sent on top-level cross-site POST for 2 minutes after being set |
| OWASP cheat sheet | Firefox and Safari do not treat cookies without the attribute as Lax |
| same | Fetch Metadata supported in all major browsers since March 2023, over 98% coverage |
