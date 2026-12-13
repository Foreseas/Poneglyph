---
name: prevent-server-side-request-forgery
description: "Keep attacker-controlled URLs, hosts or redirect targets from making a server reach internal services, cloud metadata or local files when it fetches webhooks, image or avatar URLs, link previews, imports, OAuth metadata or agent tool URLs. Use when designing or reviewing any server-side fetch of a user-, database- or model-supplied URL, or fixing a CWE-918 finding. Gives the check order (scheme, userinfo, port, resolve, classify every address, pin, re-check every redirect), the traps models usually miss: environment proxies (HTTP_PROXY, HTTPS_PROXY) that bypass resolve-and-pin, Node fetch ignoring http.Agent guards, is_global and CGNAT gaps, mapped IPv6, and a test suite that separates blocked destinations from rejected responses."
metadata:
  version: "1.0.2"
  tags: "ssrf, server-side-request-forgery, cwe-918, owasp-a10, outbound-request, url-fetch, webhook, webhook-url, avatar-url, link-preview, open-redirect, dns-rebinding, toctou, dns-pinning, curlopt-resolve, imds, imdsv2, 169.254.169.254, cloud-metadata, metadata.google.internal, rfc1918, cgnat, 100.64.0.0/10, ipv4-mapped-ipv6, ::ffff, decimal-ip, octal-ip, url-parser-discrepancy, orange-tsai, whatwg-url, cme-1304, gitlab-url-blocker, http-proxy, https-proxy, no-proxy, env-proxy, trust-env, egress-proxy, smokescreen"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Users can submit an image URL that our server downloads and stores. Secure it so nobody can reach internal addresses or cloud metadata: check order, network controls and test cases."
  resources: "references/ssrf-tables.md, references/ssrf-pitfalls.md"
  status: "partial"
  verified-by: "OWASP SSRF Prevention Cheat Sheet; Go net/http ProxyFromEnvironment docs; requests advanced docs; axios README; Node cli.md NODE_USE_ENV_PROXY; libcurl CURLOPT_RESOLVE; azu/request-filtering-agent, doyensec/safeurl and stripe/smokescreen READMEs; all read 2026-12-12; earlier local lab for the encoding table"
  not-checked: "Java and .NET client proxy defaults; undici dispatcher-level lookup hooks"
---

# Prevent server-side request forgery

Inputs: every sink that fetches a URL it did not write, its HTTP client and
version, redirect and proxy settings, the deployment network (VPC, pods,
metadata endpoint), and whether destinations are a closed set. Output: one
shared safe-fetch helper per service, network controls, and a test suite
that runs against the real client.

## Decision rules

- Closed set of destinations: take an id, look up a stored host, rebuild the URL from constants. Still resolve, classify and pin (allowlisted names can rebind).
- Open internet (image URL, webhook, preview): run this order on the first URL and on every redirect hop: parse once with one parser (reject if parsers disagree, reject control chars and backslashes); scheme http or https only; no userinfo; port 443 or 80 only; resolve A and AAAA yourself; reject if any address is not public unicast; connect to the validated address with the original name for Host, SNI and certificate checks.
- Classify with a range library and an explicit denylist, not `is_global` alone: Python counts multicast 224.0.0.0/4 as global and CGNAT 100.64.0.0/10 as neither private nor global, and NAT64 64:ff9b::7f00:1 (127.0.0.1) as global (Python 3.13.5, checked 2026-12-12). Unwrap IPv4-mapped (::ffff:0:0/96, hex form too), NAT64 64:ff9b::/96, 6to4 and Teredo first. Add your own VPC, pod and service CIDRs and fd00:ec2::254.
- Environment proxies defeat pinning: with HTTP_PROXY or HTTPS_PROXY set, the proxy resolves the target, so your check validated nothing (and agent-level guards see only the proxy address). Defaults that honour them: Python requests, httpx and urllib; Go `http.DefaultTransport` (`ProxyFromEnvironment`); axios; libcurl; Node 24+ / 22.21+ fetch when `NODE_USE_ENV_PROXY=1` or `--use-env-proxy`. Disable in the fetcher: `session.trust_env = False`, `httpx.Client(trust_env=False)`, Go `Transport{Proxy: nil}`, axios `proxy: false`, curl `CURLOPT_PROXY ""`. If egress must use a proxy, enforce the policy in the proxy (for example Stripe Smokescreen) and deny CONNECT to internal ranges.
- Node: built-in `fetch` does not use `http.Agent`, so Agent-based guards such as request-filtering-agent do not apply; use node:http/https or a client that accepts the agent, or hook the connector. Go: doyensec/safeurl wraps `http.Client` with rebinding mitigation.
- Redirects: disable automatic following; follow at most 3 manually, each hop through the full order; never downgrade https to http.
- Request: GET only, no user headers, cookies or credentials, own User-Agent (this also keeps GCP `Metadata-Flavor` and Azure `Metadata` headers out).
- Response: connect 3 s, total 10 s, stream and stop at a byte cap (do not trust Content-Length), check magic bytes, decode and re-encode images in a sandbox with a pixel cap, reject SVG or rasterize it, store only the re-encoded bytes.
- Errors to the user are identical for refused port, missing host, blocked address and bad content, with no timing detail; log URL, resolved IP and decision internally.
- Network layer always: the fetcher runs in its own worker or container whose egress blocks private, link-local and metadata ranges; AWS IMDSv2 required with hop limit 1; no or minimal IAM role. Rate-limit fetches per user.

Encoding bypass table, classification traps and failure modes:
[SSRF pitfalls](references/ssrf-pitfalls.md). Range lists and payloads:
[SSRF tables](references/ssrf-tables.md).

## Tests: two oracles, never mixed

- Destination must be blocked (loopback, decimal/hex/octal/short IPv4, mapped IPv6 metadata, private, CGNAT, multicast, a name resolving to 127.0.0.1, mixed public and private answers, redirect to 169.254.169.254, rebinding with TTL 0, file, gopher, userinfo, odd ports): assert a canary listener on loopback and a fake metadata address received zero connections, and the resolver saw at most one lookup per hop.
- Response must be rejected (oversized, slow-drip, HTML labelled image/png, decompression bomb, SVG with script): the connection to a public test server is expected; assert the fetch aborts at the limit, nothing is stored, and the user error is generic.
- Proxy test: run the blocked-destination suite with HTTP_PROXY and HTTPS_PROXY pointing at a recording proxy; it must receive nothing.
- Positive: normal PNG and JPEG over https, public-to-public redirect, IPv6-only host.
- Run through the real helper and client, not just the validator; plus an infrastructure test that the fetcher container cannot reach metadata even with the app check bypassed.

## Boundaries

Browser-side open redirects: open redirect skill. Parsing uploaded files:
untrusted uploads skill. Done when every sink uses the helper, proxies are
off or policy-enforcing, and both oracle suites pass in CI.
