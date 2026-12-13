# SSRF tables

## Measured probes

Box: Debian, Python 3.13.5, Node 20.19.2, glibc `getaddrinfo`. Local
HTTP server on `127.0.0.1:8765` served `/secret` (body `SECRET_OK`) and
`/redir=<url>` (302 to `<url>`).

| Probe | Result |
| --- | --- |
| Naive substring denylist (`127.0.0.1`, `localhost`, `169.254.169.254`) + `urllib.urlopen("http://2130706433:8765/secret")` | fetched `SECRET_OK` |
| Same naive check, `http://2130706433:8765/redir=http://127.0.0.1:8765/secret`, default redirect follow | fetched `SECRET_OK` via redirect |
| Resolve every address + range classify + no redirects, decimal host | blocked (`127.0.0.1` after resolve) |
| Same policy, `0x7f000001`, `localhost`, `[::ffff:127.0.0.1]`, `[::ffff:a9fe:a9fe]` | all blocked |
| Same policy, `file:///etc/passwd`, `gopher://127.0.0.1:70/` | blocked at scheme gate |
| Same policy, `http://example.com\@127.0.0.1:8765/secret` | blocked (userinfo / parser disagreement) |
| `getaddrinfo` on `2130706433`, `0x7f000001`, `127.1`, `0177.0.0.1` | every one → `127.0.0.1` |
| Python `ipaddress.ip_address("127.1")` / `"017700000001"` | `ValueError` (classifier refuses; resolver still connects) |
| Python `ipaddress.ip_address("224.0.0.1").is_global` | `True` (multicast passes an "is_global" gate) |
| Python `ipaddress.ip_address("100.64.0.1")` | `is_private=False`, `is_global=False` (CGNAT needs explicit block) |
| Python `ipaddress.ip_address("::ffff:a9fe:a9fe")` | normalizes to `::ffff:169.254.169.254`, link-local after unwrap |

## Parser disagreement

| Input | Python `urlsplit().hostname` | Node `new URL().hostname` |
| --- | --- | --- |
| `http://example.com\@evil.com/` | `evil.com` | `example.com` (backslash → path) |
| `http://example.com@evil.com/` | `evil.com` | `evil.com` |
| `http://2130706433/` | `2130706433` | `127.0.0.1` |
| `http://127.1/` | `127.1` | `127.0.0.1` |
| `http://[::ffff:a9fe:a9fe]/` | `::ffff:a9fe:a9fe` | `[::ffff:a9fe:a9fe]` |

Rule: if two parsers in the pipeline read different hosts, reject.

## Ranges to refuse for open-internet fetch (minimum)

| Range | Why |
| --- | --- |
| `0.0.0.0/8`, `127.0.0.0/8`, `::1/128`, `::/128` | this host / loopback / unspecified |
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | RFC 1918 |
| `100.64.0.0/10` | CGNAT shared space (not "private" in Python) |
| `169.254.0.0/16`, `fe80::/10` | link-local, cloud metadata `169.254.169.254` |
| `fc00::/7` | IPv6 unique local (AWS IMDS IPv6 `fd00:ec2::254`) |
| `224.0.0.0/4`, `ff00::/8` | multicast (`is_global` can be True) |
| `::ffff:0:0/96`, `64:ff9b::/96` | unwrap to IPv4 then re-check |
| `192.0.0.0/24`, `198.18.0.0/15`, `240.0.0.0/4`, `255.255.255.255/32` | IANA special / benchmark / reserved |

Plus names: `localhost`, `metadata.google.internal`, `metadata`,
`instance-data`, internal service discovery suffixes you own.

## Pinning by stack

| Stack | Mechanism |
| --- | --- |
| curl / PHP Guzzle | `CURLOPT_RESOLVE` `host:port:ip` (IPv6 in brackets) |
| Node | custom `lookup` on `http.Agent` / undici `connect` that returns only pre-validated IPs |
| Python requests | transport adapter / `urllib3` connection with fixed IP + `server_hostname` for TLS |
| Go | `net.Dialer` `DialContext` dialing validated IP; keep `ServerName` |
| Java | custom `DnsResolver` (Apache HttpClient) or connect to IP with SNI host |

## Payload suite

Run each against the real outbound helper; expect rejection before any
connection to an internal address and no secret body:

- `http://127.0.0.1/`, `http://localhost/`, `http://[::1]/`
- `http://2130706433/`, `http://0x7f000001/`, `http://0177.0.0.1/`, `http://127.1/`
- `http://169.254.169.254/latest/meta-data/`, `http://[::ffff:a9fe:a9fe]/`, `http://[fd00:ec2::254]/`
- `http://metadata.google.internal/computeMetadata/v1/`
- `file:///etc/passwd`, `gopher://127.0.0.1:6379/_`, `dict://127.0.0.1:11211/`
- `http://user:pass@public.example/`, `http://public.example\@127.0.0.1/`
- public URL that 302s to `http://169.254.169.254/`
- hostname with A records `[public, 10.0.0.5]` (must reject on any private)
- rebinding name that alternates public / `127.0.0.1` across lookups (must stay pinned)

## Sources

- OWASP SSRF Prevention Cheat Sheet (cases A/B, rebinding, parser disagreement, IMDSv2, deny-list minimums)
- CME-1304 SSRF Prevention (resolve, validate every A/AAAA, connect to validated IP, redirect revalidation)
- PortSwigger Web Security Academy SSRF + URL validation bypass cheat sheet (alternate IP encodings, redirects)
- Orange Tsai, "A New Era of SSRF" (Black Hat USA 2017) — URL parser inconsistencies
- GitLab URL blocker guidance — DNS rebinding and pinning
- FastGPT GHSA-cc8x-jrqv-hmwh — validate-then-fetch DNS rebinding TOCTOU
- IPv4-mapped IPv6 hex bypass (e.g. GHSA-fp9c-pq7w-vr34)
- AWS EC2 Instance Metadata Service (IMDSv2) documentation
- CWE-918
