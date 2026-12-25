---
name: prevent-host-header-attacks
description: "Prevent HTTP Host header injection and poisoning attacks: password reset poisoning, absolute links and redirects built from Host or X-Forwarded-Host, web cache poisoning via Host, routing-based SSRF at reverse proxies and load balancers, virtual-host confusion and Host: localhost authentication bypass. Covers where frameworks read the host (Django get_host and USE_X_FORWARDED_HOST, Rack and Rails request.host trusting X-Forwarded-Host, Express trust proxy, Laravel TrustProxies and TrustHosts, Spring ForwardedHeaderFilter and StrictHttpFirewall allowed hostnames, ASP.NET Core AllowedHosts and ForwardedHeaders), override headers (X-Forwarded-Host, X-Host, Forwarded host=), duplicate Host, absolute-form request lines, junk ports, nginx default_server 444 and $host vs $http_host, pinning a canonical origin from configuration, and a test checklist. Lab 57/57 on Django 6.1, Express 4/5, Rack 3.2 + Rails 8.1 HostAuthorization and nginx 1.26."
metadata:
  version: "1.0.2"
  tags: "host-header, host-header-injection, poisoned-reset-link, host-header-poisoning, host-header-attack, http-host-header, password-reset-poisoning, x-forwarded-host, x-host, x-forwarded-server, forwarded-header, rfc-7239, absolute-url, canonical-origin, allowed-hosts, django-allowed-hosts, use-x-forwarded-host, disallowedhost, rails-config-hosts, hostauthorization, laravel-trusthosts, laravel-trustproxies, express-trust-proxy, req-hostname, spring-forwardedheaderfilter, forward-headers-strategy, stricthttpfirewall, aspnetcore-allowedhosts, host-filtering, forwardedheadersmiddleware, nginx-default-server, nginx-444, server-name, virtual-host, vhost-confusion, routing-based-ssrf, duplicate-host-header, absolute-form-request-line, localhost-bypass, cache-poisoning-host, wstg-inpv-17, rfc-9110-host"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "A bounty report shows our forgot-password email links to https://evil.test/reset?token=... when the request carries X-Forwarded-Host: evil.test, and /admin answers when Host is localhost. We run nginx in front of a Django API and an Express BFF, Express has trust proxy true, Django has ALLOWED_HOSTS ['*'] and a Rails service has an empty config.hosts. Find every place the host is read, pin absolute URLs to a configured origin, fix proxy and framework host trust, and add tests for Host, X-Forwarded-Host, duplicate Host and absolute-form requests."
  resources: "references/host-header-tables.md"
  status: "verified"
  verified-by: "compared RFC 9110, 9112 and 7239, PortSwigger's Host header pages, both Kettle articles, OWASP WSTG, the documentation of Django 6.1, Rails, Laravel 13, Express, Spring, ASP.NET Core 11 and nginx, and the host code of Django, Rack, Rails, Express, Laravel and Spring"
  sources-checked: "2026-12-25"
  not-checked: "the 57 local probes were compared with the source code of the frameworks, not run again; no Ruby, PHP, Java or .NET system was tested"
---

# Prevent Host header attacks

Use when code builds absolute URLs (password reset, email verification,
invitations, OAuth redirect URIs, canonical links, sitemap, `Location`
headers, asset or script URLs) from the incoming request; when an app sits
behind nginx, a load balancer, a CDN or Kubernetes ingress that forwards
`Host` or `X-Forwarded-*`; when a reverse proxy routes by `Host` to internal
back ends; when one server hosts several virtual hosts, including internal
ones; or when a scanner reports "Host header injection" or "X-Forwarded-Host
reflected". Inputs are the proxy chain (which hop sets, appends or passes
`Host`, `X-Forwarded-Host`, `X-Forwarded-Proto`, `Forwarded`), framework
settings for trusted proxies and allowed hosts, and every code path that reads
the host. Output is a configured canonical origin for every absolute URL, an
exact host allow-list enforced at the edge and in the framework, proxies that
overwrite rather than forward client host headers, and tests that fail when a
foreign host can reach a link, cache entry or internal route.

**Cross-skill ownership.** Reset-token design, single use, expiry and the
rest of the recovery flow are `secure-password-reset-and-account-recovery`
(this skill owns only where the link host comes from). Unkeyed headers that
end up in a *shared cache* entry are `prevent-web-cache-poisoning-and-deception`.
Outbound fetches to user-supplied URLs are `prevent-server-side-request-forgery`
(this skill owns *inbound* Host-based routing to internal systems). Front-end /
back-end framing disagreements are `prevent-http-request-smuggling`.
Redirect targets taken from parameters are `prevent-open-redirect`. Origin
allow-lists for cross-origin reads are `secure-cors-configuration`, and
dangling DNS for allowed subdomains is `prevent-subdomain-takeover`. This
skill owns *which host value the server believes it is serving* and *what it
does with that value*.

## Knowledge that changes decisions

- **The host is client input.** RFC 9110 §7.2 makes `Host` the routing key
  for multi-host servers and warns that it is "a frequent target for malware
  seeking to poison a shared cache or redirect a request to an unintended
  server". Anyone can send any value with curl or Burp. PortSwigger's root
  cause statement: vulnerabilities come from "the flawed assumption that the
  header is not user controllable". OWASP WSTG-INPV-17 tests for dispatch to
  the first virtual host, redirects to the attacker domain, cache poisoning
  and reset poisoning.

- **Several headers and fields can carry the host.** Frameworks and proxies
  read `Host`, the authority in an absolute-form request line
  (`GET http://site/ HTTP/1.1`), HTTP/2 and HTTP/3 `:authority`,
  `X-Forwarded-Host`, `Forwarded: host=` (RFC 7239 §5.3) and vendor headers
  such as `X-Host`, `X-Forwarded-Server`, `X-HTTP-Host-Override` and
  `X-Original-Host`. RFC 9112 §3.2.2: when the request target is in absolute
  form, the origin server MUST ignore `Host` and use the target's authority
  (nginx lab: `GET http://app.example/` with `Host: evil.test` routes to
  `app.example` and sets `$host` to it). RFC 9112 §3.2: a server MUST answer
  400 to an HTTP/1.1 request without `Host`, with more than one `Host` line,
  or with an invalid value. nginx 1.26 returns 400 for duplicate `Host` (lab),
  but in 2013 Kettle found Varnish using the first, Apache concatenating
  all and nginx (PHP back end) the last, so a cache and an application can
  each see a different host.

- **Password reset poisoning.** If the reset link uses the request host, the
  attacker submits the victim's email with `Host: evil.test` (or
  `X-Forwarded-Host: evil.test`); the real site mails a genuine token to the
  victim, pointing at the attacker. A click, or a link scanner fetching the
  URL, leaks the token (PortSwigger). Kettle's 2013 bypasses of patched
  apps: `Host: addons.mozilla.org:@passwordreset.net` (servers ignore the
  port when picking the vhost, the link's userinfo sends the browser to the
  attacker), a space that splits a plaintext link in two, and a URL-decoded
  Host injected into mail headers. Even without link control, a reflected
  host can inject HTML into emails (dangling markup). Django lab: with
  `ALLOWED_HOSTS = ['*']`, `PasswordResetForm.save(request=...)` mails
  `http://evil.test/reset/...`; with a strict list the same call raises
  `DisallowedHost`; `domain_override='app.example'` pins the link whatever
  the request says. The durable fix is a *configured* origin: PortSwigger's
  first recommendation is to avoid using the Host header in server-side code,
  prefer relative URLs and read absolute ones from configuration.

- **Frameworks disagree on forwarded hosts (Django, Rack, Rails and Express
  tested by the author, the others from their documentation).**
  - Django 6.1: `request.get_host()` validates against `ALLOWED_HOSTS` and
    raises `DisallowedHost` (400). `X-Forwarded-Host` is used only with
    `USE_X_FORWARDED_HOST = True`, and then it *replaces* `Host` and is still
    validated; a comma list such as `app.example, evil.test` is validated as
    one string and rejected. A leading dot (`.corp.example`) matches the apex
    and every subdomain but not `evilcorp.example`. `'*'` disables the check.
    With `DEBUG = True` and an empty list only localhost names pass. Reading
    `request.META['HTTP_HOST']` directly bypasses all of it.
  - Rack 3.2 / Rails 8.1: `request.host` honours a client `X-Forwarded-Host`
    by default, even from an untrusted peer, and takes the *rightmost* value
    of a list. `ActionDispatch::HostAuthorization` (`config.hosts`) checks
    both `Host` and `X-Forwarded-Host` and returns 403 when either is not
    allowed; development defaults allow `.localhost`, `.test` and any IP, but
    an *empty list in production means no check*. Regexps are anchored by
    Rails; `config.host_authorization = { exclude: ->(r) { r.path == "/up" } }`
    lets health checks through. Plain Rack prefers `Forwarded: host=` over
    `X-Forwarded-Host`, while Rails' own `request.host` ignores it and
    `HostAuthorization` does not check it, so Rack middleware and mounted
    Rack apps can still see a foreign host: strip `Forwarded` at the proxy.
    Mailers use
    `config.action_mailer.default_url_options`, so poisoning appears when code
    passes `host: request.host`.
  - Express 4.22 and 5.3: with `trust proxy` false (default) `req.hostname`
    ignores `X-Forwarded-Host` and `X-Forwarded-Proto`. With `true` it takes
    the client's value, and from a list the *leftmost* (client-supplied)
    entry. With `'loopback'` or a subnet, a request from that peer still uses
    whatever `X-Forwarded-Host` the proxy passed on, so the proxy must
    overwrite it. Express 5 `req.host` keeps the port; Express 4 strips it.
    Express has no host allow-list; add middleware.
  - Laravel 11 to 13: `trustProxies(at: [...], headers: ...)` in
    `bootstrap/app.php` decides whose `X-Forwarded-*` count (`at: '*'` trusts
    everyone). Host validation is opt-in: `trustHosts(at: ['^app\.example$'])`
    (regex strings; subdomains of `app.url` are trusted unless
    `subdomains: false`). It is skipped in the `local` environment and in
    unit tests, so prove it on a staging system. `url()` and `route()` build
    absolute URLs from the request root unless the root is forced with
    `URL::useOrigin(config('app.url'))` (`forceRootUrl` in older versions).
  - Spring: `ForwardedHeaderFilter` (or Spring Boot
    `server.forward-headers-strategy=framework`) applies `Forwarded` and
    `X-Forwarded-*` to the request so `ServletUriComponentsBuilder` and
    redirects use them; the docs say the edge must strip these headers from
    untrusted clients, and `removeOnly` drops them without using them.
    `native` delegates to the servlet container, and Boot switches it on by
    itself when it detects a cloud platform such as Kubernetes or Heroku.
    Spring Boot 4.2 renames the setting to
    `server.request.header.forwarded.strategy` (`framework`, `web-server`,
    `none`) and reads only `X-Forwarded-*` unless `naming` is `rfc-7239`;
    from Spring Framework 7.1 the filter is told which of the two header
    families to use instead of reading both. Spring Security's
    `StrictHttpFirewall.setAllowedHostnames(Predicate)` rejects unexpected
    hostnames; the default allows any.
  - ASP.NET Core: Kestrel does not validate `Host`. Host filtering middleware
    (added by the default builder) is active only when `AllowedHosts` is set
    (semicolon list, no ports; `"*"`, `0.0.0.0` and `[::]` all allow every
    host). `UseForwardedHeaders` with
    `ForwardedHeaders.XForwardedHost` rewrites `Request.Host`; by default only
    loopback is a known proxy, `ForwardLimit` is 1 (rightmost entry) and its
    own `AllowedHosts` option restricts `X-Forwarded-Host` (empty list means
    any host; `*.contoso.com` excludes the apex).

- **Edge server configuration.** nginx picks the `server` block by
  `listen` address and port, then `server_name`; an unmatched or missing
  `Host` falls to the port's default server, which is the first block unless
  `default_server` is set. A catch-all `server { listen 80 default_server;
  server_name _; return 444; }` closes the connection without a response
  (lab: unknown and missing Host get zero bytes). `$host` is the request-line
  host, else the `Host` header, else the server name, lowercased and without
  the port; `$http_host` is the raw header. Lab: `Host: app.example:@evil.test`
  still routes to `app.example`; `$host` forwards `app.example` but
  `$http_host` forwards the junk-port value to the back end. Client
  `X-Forwarded-Host` passes through nginx unless the location sets
  `proxy_set_header X-Forwarded-Host $host;`.

- **Routing-based SSRF and virtual-host confusion.** Kettle's "Cracking the
  lens" found load balancers and reverse proxies that route by `Host` (or by
  an `@` authority in the request line) to arbitrary internal addresses,
  plus parsers that disagree about ports (`Host: target:80@collaborator`).
  Internal-only virtual hosts on the same front end as public sites are
  reachable by guessing their `Host`, and checks like "admin only from
  `Host: localhost`" are bypassed by sending that value. Some front ends
  validate `Host` only on the first request of a keep-alive connection
  (PortSwigger connection-state lab). Routing must use an allow-list of
  known hosts, and internal apps should not share a front end with public
  ones.

- **Caches turn reflection into stored attacks.** A host reflected into a
  script URL, canonical link or redirect is harmless to the attacker alone,
  but a shared cache keyed only on the real host serves it to everyone.
  Duplicate `Host`, override headers and absolute-form lines are the usual
  unkeyed gadgets; keying rules belong to
  `prevent-web-cache-poisoning-and-deception`.

## Method

1. Draw the request path: client, CDN, load balancer, ingress, app server,
   framework. For each hop record whether it sets, appends, passes or strips
   `Host`, `X-Forwarded-Host`, `X-Forwarded-Proto`, `X-Forwarded-For` and
   `Forwarded`, and whether it routes by `Host`.
2. Inventory host reads in code: `get_host`, `build_absolute_uri`,
   `request.host`, `request.base_url`, `req.hostname`, `req.get('host')`,
   `url()`, `route()`, `ServletUriComponentsBuilder`, `Request.Host`, raw
   header maps, template variables such as `{{ request.get_host }}`, and
   mailers, job workers and webhooks that receive a host captured at request
   time.
3. Pin absolute URLs that leave the request (emails, push, OAuth
   `redirect_uri`, invitations, exports, canonical links) to a configured
   origin (`SITE_URL`, `APP_URL`, `default_url_options`, `domain_override`,
   a forced root URL). Use relative URLs where the browser resolves them.
4. Enforce an exact host allow-list at the edge (named `server_name` blocks
   plus a `default_server` that returns 444 or 421) and in the framework
   (`ALLOWED_HOSTS`, `config.hosts`, `trustHosts`, `AllowedHosts`,
   `setAllowedHostnames`, or Express middleware). No `'*'`, no empty
   production list, no unanchored suffix matching.
5. Make the last trusted proxy overwrite forwarded headers
   (`proxy_set_header Host $host; proxy_set_header X-Forwarded-Host $host;`)
   and strip `Forwarded`, `X-Host` and similar headers it does not set. Trust
   forwarded headers in the framework only from those proxy addresses
   (`trust proxy` subnet, `trustProxies(at:)`, `KnownProxies` /
   `KnownIPNetworks`, called `KnownNetworks` before .NET 10), and enable
   `X-Forwarded-Host` only where the proxy
   rewrites `Host`.
6. Never authorize by host: no "admin if `Host` is localhost", no internal
   vhost on the public listener, and proxies route only to known hosts.
7. Add the tests below for every public entry point and keep them in CI.

## Testing notes (authorized targets only)

Send, per entry point and per hop you can reach: `Host: evil.test`;
a valid `Host` plus `X-Forwarded-Host`, `X-Host`, `X-Forwarded-Server` and
`Forwarded: host=evil.test`; two `Host` lines in both orders; an
absolute-form line with a different `Host`; `Host: site:@evil.test` and
`Host: site:evil`; no `Host` with HTTP/1.0; `Host: localhost` and internal
names on admin paths; and a second request with a foreign `Host` on a
keep-alive connection that started valid. Trigger forgot-password, email
verification and invitation flows with each variant and inspect the mailed
link with an out-of-band collaborator domain. Watch for reflections in
`Location`, `<link rel=canonical>`, script and asset URLs, and check whether
a cache HIT replays them. A finding needs an observable effect (foreign link
mailed, reflected value cached or served, internal route reached); a 200
response for an unknown host alone is a hardening gap.

## Boundaries and failure modes

Typical failures: `ALLOWED_HOSTS = ['*']` or empty `config.hosts` in
production; `trust proxy` true or `trustProxies(at: '*')` on an app reachable
without the proxy; proxies that pass client `X-Forwarded-Host` through;
mailers built from `request.host`; a host allow-list that only checks
`Host` while the framework uses `X-Forwarded-Host`; `$http_host` forwarded
instead of `$host`; health checks fixed by disabling host checks instead of
excluding one path; and assuming TLS SNI equals `Host` (they are separate
inputs, RFC 9110 §7.4 lets a server reply 421). Out of scope: DNS rebinding
against the client's browser (a host allow-list still helps), and
`Origin` / `Referer` checks for CSRF.

Completion means every absolute URL that leaves the request comes from
configuration, the edge rejects unknown hosts with a catch-all default
server, every framework has an explicit non-wildcard host allow-list,
forwarded headers are trusted only from known proxy addresses and are
overwritten by the last proxy, no access decision depends on the host, and
tests send foreign `Host` and override headers through the real proxy chain.

Read [the reference tables](references/host-header-tables.md) for the header
and request-line inputs, framework host behaviour, per-framework
configuration snippets, the proxy configuration, attack-to-control mapping
and lab results.

## Sources

- PortSwigger Web Security Academy, HTTP Host header attacks (root cause,
  prevention list) and password reset poisoning -
  https://portswigger.net/web-security/host-header and
  https://portswigger.net/web-security/host-header/exploiting/password-reset-poisoning
- James Kettle, "Practical HTTP Host header attacks" (2013; reset
  poisoning, cache poisoning, duplicate Host) -
  https://www.skeletonscribe.net/2013/05/practical-http-host-header-attacks.html
- James Kettle, "Cracking the lens: targeting HTTP's hidden attack-surface"
  (2017; routing-based SSRF, request-line `@`, port parsing) -
  https://portswigger.net/research/cracking-the-lens-targeting-https-hidden-attack-surface
- OWASP WSTG v4.2, WSTG-INPV-17 Testing for Host Header Injection -
  https://wstg.owasp.org/v4.2/4-Web_Application_Security_Testing/07-Input_Validation_Testing/17-Testing_for_Host_Header_Injection/
- RFC 9110 §7.2 Host and :authority, §7.4 Rejecting Misdirected Requests -
  https://www.rfc-editor.org/rfc/rfc9110
- RFC 9112 §3.2 Request target and Host, §3.2.2 absolute-form -
  https://www.rfc-editor.org/rfc/rfc9112
- RFC 7239 Forwarded HTTP Extension, §5.3 host, §8.1 header validity -
  https://www.rfc-editor.org/rfc/rfc7239
- Django settings: ALLOWED_HOSTS, USE_X_FORWARDED_HOST -
  https://docs.djangoproject.com/en/stable/ref/settings/#allowed-hosts
- Rails Guides, Configuring: ActionDispatch::HostAuthorization -
  https://guides.rubyonrails.org/configuring.html#actiondispatch-hostauthorization
- Laravel 13.x Requests: Configuring Trusted Proxies and Trusted Hosts -
  https://laravel.com/docs/13.x/requests#configuring-trusted-proxies
- Express, behind proxies (`trust proxy`) - https://expressjs.com/en/guide/behind-proxies/
- Spring Framework, Forwarded Headers filter -
  https://docs.spring.io/spring-framework/reference/web/webmvc/filters.html
- Spring Boot how-to, running behind a front-end proxy -
  https://docs.spring.io/spring-boot/how-to/webserver.html and the 4.2
  release notes (renamed settings) -
  https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.2-Release-Notes
- Spring Security `StrictHttpFirewall` API (setAllowedHostnames) -
  https://docs.spring.io/spring-security/reference/api/java/org/springframework/security/web/firewall/StrictHttpFirewall.html
- ASP.NET Core host filtering with Kestrel -
  https://learn.microsoft.com/en-us/aspnet/core/fundamentals/servers/kestrel/host-filtering
- ASP.NET Core, configure for proxy servers and load balancers -
  https://learn.microsoft.com/en-us/aspnet/core/host-and-deploy/proxy-load-balancer
- nginx, How nginx processes a request (default_server, 444) and core
  module `$host` - https://nginx.org/en/docs/http/request_processing.html
  and https://nginx.org/en/docs/http/ngx_http_core_module.html
