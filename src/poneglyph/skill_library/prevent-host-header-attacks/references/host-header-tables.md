# Host header tables

Reference data for prevent-host-header-attacks. Lab numbers refer to
`labs/hh-lab` (`run_all.sh`): `dj_lab.py` (Django 6.1.2, 18/18),
`ex_lab.js` (Express 4.22.3 and 5.3.0, 15/15), `rails_lab.rb` (Rack 3.2.7 and
actionpack 8.1.4 `HostAuthorization`, 14/14) and `ngx_lab.py` (nginx 1.26.3
in front of a Python echo back end, 10/10). Total 57/57. The test files are
the author's own and not part of this library. Behaviour can change
between versions; re-run the probes after upgrades.

## Where the host can come from

| Input | Example | Who reads it |
| --- | --- | --- |
| `Host` header | `Host: evil.test` | Every HTTP/1.1 server and framework |
| Absolute-form request line | `GET http://app.example/ HTTP/1.1` + `Host: evil.test` | RFC 9112 §3.2.2: origin MUST use the request-line authority; nginx routes by it and sets `$host` to it (lab) |
| HTTP/2, HTTP/3 `:authority` | pseudo-header | Replaces `Host` (RFC 9110 §7.2); proxies translate it on downgrade |
| Duplicate `Host` | two `Host:` lines | RFC 9112 §3.2: MUST 400. nginx 1.26: 400 (lab). 2013: Varnish first, Apache concatenated, nginx+PHP last (Kettle) |
| Junk port / userinfo | `Host: app.example:@evil.test` | nginx routes by hostname, `$host` = `app.example`, `$http_host` = raw (lab); Django and Rails reject (lab) |
| `X-Forwarded-Host` | `X-Forwarded-Host: evil.test` | Rack/Rails always; Django if `USE_X_FORWARDED_HOST`; Express if `trust proxy`; Laravel/Symfony if proxy trusted; Spring with `ForwardedHeaderFilter`; ASP.NET with `ForwardedHeaders.XForwardedHost` |
| `Forwarded: host=` | `Forwarded: for=1.2.3.4;host=evil.test;proto=https` | RFC 7239 §5.3; Rack (before `X-Forwarded-Host`; Rails' own `request.host` ignores it), Spring (only if chosen from Framework 7.1 / Boot 4.2 on) and some proxies |
| Vendor headers | `X-Host`, `X-Forwarded-Server`, `X-HTTP-Host-Override`, `X-Original-Host` | Specific frameworks, CDNs and plugins; inventory per stack |

## Forwarded-host behaviour per framework (lab-verified where marked)

| Framework | Default with client `X-Forwarded-Host` | Comma list | Host allow-list |
| --- | --- | --- | --- |
| Django 6.1 | Ignored (`USE_X_FORWARDED_HOST = False`) (lab 8) | Whole string validated, rejected (lab 11) | `ALLOWED_HOSTS`, applies to `get_host()` and therefore `build_absolute_uri` and `PasswordResetForm` (lab 1-7, 15) |
| Rack 3.2 / Rails 8.1 | **Used**, even from untrusted peer (lab R1, R2) | Rightmost value (lab R3) | `config.hosts`; checks `Host` and `X-Forwarded-Host` (lab R4-R11); empty = off in production (lab R12) |
| Express 4 / 5 | Ignored (`trust proxy` false) (lab E1) | With `trust proxy` true: leftmost, client value (lab E5) | None built in |
| Laravel 11 to 13 | Used only if peer is in `trustProxies(at:)` | Symfony Request rules | `trustHosts(at:)`, opt-in, regex, subdomains of `app.url` trusted by default; not enforced in `local` and unit tests |
| Spring MVC / Boot | Ignored unless `ForwardedHeaderFilter` or `server.forward-headers-strategy` (from Boot 4.2 `server.request.header.forwarded.strategy`); on by default when Boot detects a cloud platform | Filter / container specific | Spring Security `StrictHttpFirewall.setAllowedHostnames` (default any) |
| ASP.NET Core | Ignored unless `ForwardedHeaders.XForwardedHost` | `ForwardLimit` 1: rightmost entry | `AllowedHosts` (host filtering, off when unset); `ForwardedHeadersOptions.AllowedHosts` for forwarded host |

## Configuration snippets

| Stack | Configuration |
| --- | --- |
| Django | `ALLOWED_HOSTS = ["app.example", ".api.example"]`; `USE_X_FORWARDED_HOST = True` only behind a proxy that overwrites it; reset links via `PasswordResetForm.save(domain_override="app.example", use_https=True)` or `django.contrib.sites` with the right `SITE_ID` |
| Rails | `config.hosts << "app.example"`; `config.hosts << ".api.example"`; `config.host_authorization = { exclude: ->(request) { request.path == "/up" } }`; `config.action_mailer.default_url_options = { host: "app.example", protocol: "https" }` |
| Laravel | `->withMiddleware(function (Middleware $middleware): void { $middleware->trustProxies(at: ['10.0.0.0/8']); $middleware->trustHosts(at: ['^app\.example$'], subdomains: false); })`; `APP_URL=https://app.example` and `URL::useOrigin(config('app.url'))` for generated links |
| Express | `app.set('trust proxy', '10.0.0.0/8')` (never `true` unless the app is unreachable except via the proxy); middleware: `if (!ALLOWED.has(req.hostname)) return res.sendStatus(421)`; build links from `process.env.PUBLIC_ORIGIN` |
| Spring Boot | `server.forward-headers-strategy=framework` (or `native`; from 4.2 `server.request.header.forwarded.strategy=framework` or `web-server`) only behind a stripping proxy, `none` otherwise; `StrictHttpFirewall fw = new StrictHttpFirewall(); fw.setAllowedHostnames(h -> h.equals("app.example"));`; links from a configured base URL |
| ASP.NET Core | `"AllowedHosts": "app.example;api.example"` in appsettings; `services.Configure<ForwardedHeadersOptions>(o => { o.ForwardedHeaders = ForwardedHeaders.XForwardedFor \| ForwardedHeaders.XForwardedProto; o.KnownProxies.Add(IPAddress.Parse("10.0.0.10")); })`; add `XForwardedHost` only with `o.AllowedHosts` set |
| nginx (edge) | `server { listen 443 ssl default_server; server_name _; ssl_reject_handshake on; }` or `listen 80 default_server; return 444;`; app block `server_name app.example;` with `proxy_set_header Host $host; proxy_set_header X-Forwarded-Host $host; proxy_set_header X-Forwarded-Proto $scheme; proxy_set_header Forwarded "";` |

`ssl_reject_handshake` exists since nginx 1.19.4; older versions need a
default TLS server with a dummy certificate.

## Attack to control map

| Attack | What the attacker sends | Primary control | Depth |
| --- | --- | --- | --- |
| Password reset poisoning | `Host` / `X-Forwarded-Host: evil.test` on forgot-password | Link origin from configuration | Framework host allow-list, proxy overwrite |
| Link or redirect poisoning (verify email, invite, `Location`, canonical) | Same headers on any page that builds absolute URLs | Relative URLs or configured origin | Allow-list |
| Cache poisoning via Host | Duplicate `Host`, override header, absolute-form line, junk port | Reject at edge; key or strip in cache (`prevent-web-cache-poisoning-and-deception`) | Never reflect host into cached bodies |
| Routing-based SSRF | Internal IP or name in `Host` or request-line authority at a proxy that routes by it | Proxy routes only to a fixed host map | Network segmentation |
| Internal vhost exposure | Guessed internal `Host` on public listener | Separate listeners or front ends for internal apps | Default server 444 |
| Host-based auth bypass | `Host: localhost` on `/admin` | Authorize by identity and network, not host | Allow-list rejects `localhost` publicly |
| Connection-state bypass | Valid first request, foreign `Host` on the next keep-alive request | Validate every request | Close connections on mismatch |

## Lab results

| # | Claim | Result |
| --- | --- | --- |
| D1 | Django rejects unknown `Host` (`DisallowedHost`) | pass |
| D2 | Allowed host with port accepted | pass |
| D3 | `app.example:@evil.test` rejected | pass |
| D4 | Trailing dot `app.example.` accepted | pass |
| D5-D7 | `.corp.example` matches apex and subdomains, not `evilcorp.example` | pass |
| D8 | `X-Forwarded-Host` ignored by default | pass |
| D9-D10 | With `USE_X_FORWARDED_HOST`, XFH replaces Host and is validated | pass |
| D11 | XFH comma list rejected (validated as one string) | pass |
| D12-D13 | `ALLOWED_HOSTS = ['*']` accepts any host; reset email links to `evil.test` | pass |
| D14 | `domain_override` pins the reset link | pass |
| D15 | Strict list makes `PasswordResetForm.save` raise `DisallowedHost` | pass |
| D16 | `request.META['HTTP_HOST']` returns the raw unvalidated value | pass |
| D17-D18 | `DEBUG=True` + empty list: localhost only | pass |
| E1-E2 (x2) | Express 4 and 5 default ignore `X-Forwarded-Host` and `-Proto` | pass |
| E3-E5 (x2) | `trust proxy` true: client XFH and proto used, leftmost list entry | pass |
| E6 (x2) | `trust proxy` loopback: proxy peer passes client XFH through | pass |
| E7 (x2) | `trust proxy` subnet, untrusted peer: XFH ignored | pass |
| E8 | Express 5 `req.host` keeps the port, Express 4 strips it | pass |
| R1-R3 | Rack / ActionDispatch `request.host` uses client XFH, rightmost entry | pass |
| R4-R11 | `HostAuthorization`: unknown 403, listed and port ok, dot entries, lookalike, evil XFH, junk port | pass |
| R12 | Empty hosts list performs no check | pass |
| R13 | Unanchored regexp is anchored | pass |
| R14 | `exclude` lambda passes health check path | pass |
| N1-N2 | nginx default_server `return 444` closes unknown and missing Host | pass |
| N3 | Known host served | pass |
| N4 | Duplicate `Host` gets 400 | pass |
| N5 | Absolute-form authority beats `Host` | pass |
| N6 | `Host` matched case-insensitively, `$host` lowercased | pass |
| N7-N8 | `proxy_set_header X-Forwarded-Host $host` overwrites; without it client XFH reaches back end | pass |
| N9-N10 | Junk port routes by hostname; `$host` clean, `$http_host` raw | pass |
