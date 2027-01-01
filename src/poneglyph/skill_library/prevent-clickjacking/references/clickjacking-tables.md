# Clickjacking tables

Reference data for prevent-clickjacking. Header semantics follow the WHATWG
HTML Standard (X-Frame-Options processing model) and W3C CSP Level 3
(`frame-ancestors`). Lab numbers refer to the author's own script, which is not
part of this library (Playwright driving Google Chrome 155 headless, hostnames
`victim.test`, `a.victim.test` and `evil.test` mapped to 127.0.0.1; 31/31
passing).

## Header decision matrix

| Need | Send | Avoid |
| --- | --- | --- |
| Never framed (default for login, settings, OAuth consent, payments, admin) | `Content-Security-Policy: frame-ancestors 'none'` + `X-Frame-Options: DENY` | Relying on `default-src 'none'` |
| Framed only by own origin | `frame-ancestors 'self'` + `X-Frame-Options: SAMEORIGIN` | Sandboxed own frames without `allow-same-origin` (opaque, never match `'self'`) |
| Framed by own origin and named partners | `frame-ancestors 'self' https://partner.example` + `X-Frame-Options: SAMEORIGIN` (ignored by modern browsers because frame-ancestors is enforced) | `X-Frame-Options: ALLOW-FROM` (ignored, fails open) |
| Widget framed by arbitrary sites | No frame restriction on the widget route only; Intersection Observer v2 click validation; low-impact actions; top-level confirmation for anything sensitive | Putting account or payment actions inside the widget |
| Rolling out a new allowlist | `Content-Security-Policy-Report-Only: frame-ancestors ...; report-to ...` while the current XFO stays | Assuming Report-Only blocks or overrides XFO |

## X-Frame-Options outcomes (HTML Standard, confirmed in lab)

| Header value(s) | Result | Lab |
| --- | --- | --- |
| absent | embedding allowed | 1 |
| `DENY` | embedding disallowed, even same-origin | 2 |
| `SAMEORIGIN` | allowed only if every ancestor is same-origin | 3, 4, 5, 22 |
| `ALLOW-FROM https://x/` | invalid, treated as absent: embeddable from anywhere | 6 |
| `ALLOWALL` / other single invalid value | treated as absent | spec |
| `SAMEORIGIN` and `DENY` (one header or two) | embedding disallowed | 7 |
| `SAMEORIGIN, SAMEORIGIN` | same-origin embedding allowed | spec |
| `INVALID, INVALID` | treated as absent | 8 |
| any value, but enforced CSP has `frame-ancestors` | XFO ignored | 15 |
| any value, CSP `frame-ancestors` only in Report-Only | XFO still applies | 16 |
| `<meta http-equiv="X-Frame-Options">` | no effect | OWASP |

## frame-ancestors behaviour (CSP3, confirmed in lab)

| Situation | Result | Lab |
| --- | --- | --- |
| `'none'` with same-origin parent | blocked | 9 |
| `'self'` cross-site / same-origin parent | blocked / allowed | 10, 11 |
| `default-src 'none'` without frame-ancestors | frameable (no fallback) | 12 |
| `<meta>` CSP `frame-ancestors 'none'` | ignored | 13 |
| Report-Only `frame-ancestors 'none'` | not blocked (report only) | 14 |
| `http://*.victim.test` from `a.victim.test` / from apex `victim.test` | allowed / blocked | 17, 18 |
| Two enforced CSP headers `*` and `'self'` | strictest wins (blocked cross-site) | 19 |
| Scheme-source `http:` or `https:` | any site on that scheme may frame | 20 |
| Nested `evil > victim > victim('self')` | blocked: every ancestor checked | 21 |
| Framed document itself sandboxed, ancestors same-origin | allowed (check is on ancestors) | 23 |
| Ancestor is a sandboxed (opaque-origin) frame | `'self'` and XFO `SAMEORIGIN` both block | 24, 25 |
| Response URL is local (`about:`, `blob:`, `data:`) | not checked by frame-ancestors | spec |

## Server and framework configuration

| Layer | Configuration | Pitfall |
| --- | --- | --- |
| nginx | `add_header Content-Security-Policy "frame-ancestors 'none'" always;` and `add_header X-Frame-Options DENY always;` | Without `always` only 200/201/204/206/301/302/303/304/307/308 get headers; any `add_header` in a `location` drops inherited ones unless `add_header_inherit merge;` (1.29.3+) |
| Apache httpd | `Header always set Content-Security-Policy "frame-ancestors 'none'"` | Default `onsuccess` table is not applied to locally generated non-2xx responses (redirects, `ErrorDocument`); use `always` |
| Django | `XFrameOptionsMiddleware` (default `DENY`), `X_FRAME_OPTIONS`, `@xframe_options_sameorigin`, `@xframe_options_exempt` | Middleware skips responses that already have XFO; exempt decorators copied onto sensitive views; set CSP frame-ancestors separately (Django 6.0+ `SECURE_CSP` with the CSP middleware, or a third-party middleware) |
| Spring Security | default `X-Frame-Options: DENY`; `headers.frameOptions(f -> f.sameOrigin())`; `contentSecurityPolicy("frame-ancestors 'self'")` | `frameOptions().disable()` added for H2 console or embeds left on globally |
| Rails | `action_dispatch.default_headers` includes `X-Frame-Options: SAMEORIGIN`; CSP initializer `policy.frame_ancestors :self` | Removing the default header for one embed route instead of overriding per controller |
| Express + Helmet | default CSP includes `frame-ancestors 'self'`, `xFrameOptions` defaults to `SAMEORIGIN` | Helmet does not support `ALLOW-FROM`; disabling CSP to fix another directive also drops frame-ancestors |
| ASP.NET Core | antiforgery adds `X-Frame-Options: SAMEORIGIN` on views using tokens | `SuppressXFrameOptionsHeader = true`; pages without antiforgery get nothing; add CSP via middleware |
| CDN / object storage SPA | response-header policy (CloudFront, Fastly, Cloudflare Transform Rules) adding CSP on HTML | `index.html` served from bucket without headers; origin header overwritten or stripped |

## Attack variant to control map

| Variant | Framing headers help? | Control |
| --- | --- | --- |
| Classic transparent iframe overlay | yes | `frame-ancestors` + XFO |
| Prefilled form via GET parameters | yes | headers; do not accept state-changing defaults from query strings |
| Multi-step clickjacking | yes | headers; confirmation steps in top-level window |
| Clickjacking as DOM XSS carrier | yes for the framing | headers plus fix the XSS (`prevent-cross-site-scripting`) |
| Same-site sibling attacker page | yes (SameSite does not) | exact-origin `frame-ancestors`; no user content on sibling subdomains |
| Frame-buster bypass (sandbox, double framing, 204 flushing) | yes, busters do not | headers instead of busters |
| DoubleClickjacking (popup + `window.opener` swap, close on mousedown) | no | server-side transaction authorization; disabled-until-interaction buttons |
| Embeddable widget overlay | no (widget must be frameable) | Intersection Observer v2 `isVisible` plus minimum visible time |
| DOM-based extension clickjacking (password-manager autofill hidden by the page) | no | extension-side: shadow DOM, visibility checks, native popup confirmation |
| Cross-site `<object>` / `<embed>` navigations | yes | `frame-ancestors`; Fetch Metadata reject `Sec-Fetch-Dest: object` and `embed` cross-site |

## Intersection Observer v2 visibility rules (web.dev)

| Condition on target or containing block chain | `isVisible` |
| --- | --- |
| Fully unoccluded, opacity 1, no filter, at most 2D translate or proportional upscale | `true` (lab 30) |
| Any opacity < 1.0 (for example 0.99 or 0.5) | `false` (lab 31) |
| Any CSS filter (even `grayscale(0.01%)`) | `false` |
| Other transforms (rotate, skew, downscale) | `false` |
| Occlusion that the browser cannot rule out | `false` |
| `trackVisibility: true` requires `delay >= 100` ms; feature-detect `isVisible === undefined` | |

## Lab results (31/31)

1-8 XFO absent, DENY, SAMEORIGIN (cross-site, same-origin, same-site
sibling), ALLOW-FROM fail-open, conflicting values block, double invalid
ignored. 9-22 frame-ancestors none/self, no default-src fallback, meta
ignored, Report-Only non-blocking, enforced CSP overrides XFO DENY while
Report-Only does not, subdomain wildcard excludes apex, multiple policies
intersect, scheme-source allows any site, nested ancestors checked for both
CSP and XFO SAMEORIGIN. 23-25 sandbox: framed document sandboxed still
loads; opaque sandboxed ancestor fails `'self'` and SAMEORIGIN. 26-27
SameSite=Lax cookie withheld in a cross-site iframe but sent to a same-site
sibling's iframe. 28-29 frame buster neutralised by
`sandbox="allow-scripts allow-forms"`, and Chrome blocks an unsandboxed
cross-origin frame's top navigation without user activation (exception
thrown). 30-31 Intersection Observer v2 `isVisible` true at opacity 1,
false at opacity 0.5.
