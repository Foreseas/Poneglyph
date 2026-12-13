# SSRF pitfalls

Background for the prevent-server-side-request-forgery skill. Sources:
OWASP Server Side Request Forgery Prevention Cheat Sheet (read 2026-12-12),
CME-1304, PortSwigger URL validation bypass research, Orange Tsai URL parser
research; proxy facts from the Go net/http, requests, axios, Node and libcurl
docs read 2026-12-12.

## Proxy behaviour by client (check your version)

| Client | Honours proxy env vars by default | Turn off |
| --- | --- | --- |
| Python requests | yes: http_proxy, https_proxy, no_proxy, all_proxy (and uppercase) | `Session.trust_env = False` or explicit empty proxies |
| Python httpx | yes | `trust_env=False` |
| Python urllib.request | yes (ProxyHandler from environment) | build an opener with `ProxyHandler({})` |
| Go net/http DefaultTransport | yes, ProxyFromEnvironment; host "localhost" is never proxied | custom `http.Transport{Proxy: nil}` |
| axios (Node) | yes, http_proxy/https_proxy/no_proxy; on newer Node it can defer to native env proxy support | `proxy: false` |
| Node built-in fetch / http | only with `NODE_USE_ENV_PROXY=1` or `--use-env-proxy` (added v24.0.0, v22.21.0) | leave unset in the fetcher process |
| libcurl / curl | yes (http_proxy lowercase, HTTPS_PROXY, ALL_PROXY, NO_PROXY) | `CURLOPT_PROXY ""` or `CURLOPT_NOPROXY "*"` |

When a proxy is in the path, `CURLOPT_RESOLVE`, custom lookups and
Agent-level IP filters act on the proxy connection, not on the target.

### Why string denylists fail (measured)

In a local lab (Python 3.13.5, Node 20.19.2, glibc resolver), a naive check
that blocks only the substrings `127.0.0.1`, `localhost` and
`169.254.169.254` let these through and `urllib` fetched a local secret:

| Payload host | String denylist | `getaddrinfo` / WHATWG |
| --- | --- | --- |
| `127.0.0.1` | blocked | loopback |
| `2130706433` (decimal) | **allowed**, fetch `SECRET_OK` | → `127.0.0.1` |
| `0x7f000001` | allowed | → `127.0.0.1` |
| `127.1` | allowed | → `127.0.0.1` |
| `0177.0.0.1` (octal) | allowed | → `127.0.0.1` |
| `[::ffff:a9fe:a9fe]` | allowed (no dotted metadata string) | → `169.254.169.254` mapped |
| `169%2e254%2e169%2e254` | allowed until decoded | metadata after decode |

Node's WHATWG `URL` normalizes `http://2130706433/` to host `127.0.0.1`;
Python `urlsplit` keeps hostname `2130706433`. Two parsers, two hosts —
build policy on *resolved addresses*, not on the raw hostname string.
Python `urlsplit("http://example.com\\@evil.com/").hostname` is
`evil.com` while Node `new URL(...)` reads host `example.com`: reject
URLs where parsers disagree rather than picking one reading.

### Address classification traps

- `ipaddress.IPv4Address.is_global` is **True** for multicast
  `224.0.0.1`. Using "allow if `is_global`" as the only gate opens
  multicast SSRF.
- CGNAT `100.64.0.0/10` is neither `is_private` nor `is_global` in
  Python 3.13. Treat it (and other IANA special ranges you do not
  intend to reach) as dangerous explicitly.
- IPv4-mapped IPv6 (`::ffff:a9fe:a9fe`, `::ffff:169.254.169.254`) must
  be unwrapped to the embedded v4 before the private/link-local check;
  guards that only regex `::ffff:\d+\.\d+\.\d+\.\d+` miss the hex form
  (see IPv4-mapped bypass advisories).
- Metadata hostnames (`metadata.google.internal`, `metadata`,
  `instance-data`) resolve inside cloud VPCs; block the names *and*
  `169.254.0.0/16` / `fd00:ec2::/64` style link-local ranges.

### Cloud metadata is the high-value target

AWS IMDSv1 answers on `169.254.169.254` with no session token; SSRF to
`/latest/meta-data/iam/security-credentials/` yields role keys. IMDSv2
(session-oriented `PUT /latest/api/token`) raises the bar for trivial
GET-based SSRF but does not replace application allowlisting or egress
controls. Prefer IMDSv2 required, block link-local from app security
groups where possible, and still run the resolve-check-pin path in
code.

## Failure modes

- **Validate-then-re-resolve (DNS rebinding TOCTOU).** Check passes on a
  public A record; connect-time lookup returns `169.254.169.254`. Fix:
  pin.
- **Hostname allowlist without IP check.** `partner.example` rebinds to
  internal IP. Fix: pin + range check even for allowlisted names.
- **`is_global` / "not private" alone.** Misses multicast and CGNAT.
- **String / regex denylist.** Decimal, octal, hex, short, encoded dots,
  mapped IPv6, DNS names (`localtest.me`, `*.nip.io` → 127.0.0.1).
- **Following redirects after a clean first hop.**
- **Parser shopping.** One library allows, another fetches a different
  host (`\` / `@` / `#` tricks).
- **Trusting HTTPS or a signature on the URL.** TLS to an attacker host
  that redirects internally still works; a MAC on the URL string does
  not bind the resolved address.
- **IMDSv2 as the only control.** Other internal HTTP services remain
  reachable; some metadata paths and non-AWS clouds differ.
- **Open MCP/tool fetch.** Agent tool servers with egress and a
  user- or model-supplied URL are SSRF by design unless the tool runs
  the same policy.
- **Environment proxy in the fetch path.** Resolve-check-pin passes, the proxy fetches the internal target. Fix: disable env proxies in the fetcher or enforce the policy in the proxy.
- **Test oracle mixed up.** Expecting "no connection" for response-size or content tests makes them fail or be skipped; those tests need a connection to a public test server and assert rejection of the response.
