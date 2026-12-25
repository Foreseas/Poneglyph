---
name: prevent-http-request-smuggling
description: "Stop HTTP request smuggling / desync (CWE-444) when front-end and back-end disagree on where one request ends on a reused connection: reject or normalize dual Content-Length + Transfer-Encoding (RFC 9112 §6.1/§6.3 TE overrides CL and ought to be an error; MUST close after dual-header handling); treat TE obfuscation and duplicate TE as hostile; prefer HTTP/2 end-to-end and strip/regenerate length metadata on any H2→H1 downgrade (H2.CL / H2.TE); never assume methods have no body (CL.0 / client-side desync); disable or strictly limit back-end connection reuse when normalization is incomplete; proven with a Python framing lab where CL.TE leaves SMUGGLED as back-end leftover, TE.CL and TE.TE dual-header disagree on boundaries, and reject-both+close clears leftover."
metadata:
  version: "1.0.2"
  tags: "http-request-smuggling, request-smuggling, http-desync, desync, cwe-444, cl-te, te-cl, te-te, h2-cl, h2-te, http2-downgrade, transfer-encoding, content-length, chunked, rfc-9112, connection-reuse, request-tunnelling, cl0, client-side-desync, portswigger, kettle, reverse-proxy, load-balancer, http-parser"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our edge speaks HTTP/2 to clients and downgrades to HTTP/1.1 keep-alive pools toward app servers. A bounty showed a dual Content-Length + Transfer-Encoding request desyncing the proxy from the origin so a smuggled prefix hit another user's request. Inventory every hop's framing rules, reject ambiguous dual-header and obfuscated TE messages with connection close, prefer HTTP/2 end-to-end or regenerate CL/TE on downgrade, and add regression probes for CL.TE, TE.CL, TE.TE, and H2 downgrade gadgets against the real chain."
  resources: "references/request-smuggling-tables.md"
---

# Prevent HTTP Request Smuggling

Use when designing, reviewing, or fixing any HTTP chain with more than one
parser on a persistent connection: reverse proxies, API gateways, CDNs, load
balancers, service meshes, WAFs, language HTTP servers, and app frameworks that
forward or reuse upstream sockets. Also when a scanner or bounty reports
CWE-444 / HTTP request smuggling / HTTP desync, when CL.TE or TE.CL timing
probes succeed, when HTTP/2 is terminated at the edge and rewritten to
HTTP/1.1 upstream, or when fixing cache poisoning / ACL bypass findings that
were actually desync. Inputs are every hop's protocol version, whether
back-end connections are reused, how each hop chooses `Content-Length` versus
`Transfer-Encoding`, and how HTTP/2 requests are downgraded. Produce a hop
inventory, the hardening for each boundary, and a probe suite run against the
real chain (or a faithful lab).

## Knowledge that changes decisions

- Request smuggling is a *framing disagreement* on a *reused* connection, not
  an application input-sanitization bug. PortSwigger (Watchfire 2005;
  Kettle "HTTP Desync Attacks" and later HTTP/2 / browser-powered work) shows
  the attacker craft one on-wire message that the front-end forwards as a
  single request while the back-end sees a prefix of a *second* request left
  in the socket buffer. The next victim request on that pooled connection is
  rewritten. Without connection reuse, classic prefix-poisoning fails; request
  tunnelling can still matter—do not treat "we disabled keep-alive" as the
  only control.
- HTTP/1.1 offers two body-length mechanisms. RFC 9112 §6.3 precedence: if
  both `Transfer-Encoding` and `Content-Length` are present, TE overrides CL,
  and such a message "ought to be handled as an error." §6.1 adds: a server
  MAY reject dual-header requests or process via TE alone, and **MUST close
  the connection** after responding to such a request. Sending both is
  forbidden for senders (§6.2). Tolerating dual headers without close is how
  CL.TE / TE.CL chains stay exploitable even when each hop is "RFC-ish"
  alone.
- Classic variants (PortSwigger Academy naming):
  - **CL.TE** — front-end uses Content-Length; back-end uses Transfer-Encoding
    (chunked). Lab: CL=13 consumes through `SMUGGLED`; TE stops at the `0`
    chunk and leaves `SMUGGLED` as leftover.
  - **TE.CL** — the reverse. Lab: TE consumes the full chunked message; CL=3
    leaves a `SMUGGLED...` prefix.
  - **TE.TE** — both support TE, but obfuscation (`Transfer-Encoding: xchunked`,
    duplicate TE lines, tab/space before the name, `Transfer-Encoding: chunked\r\nTransfer-Encoding: x`, …) makes only one hop honor TE. Lab: dual TE
    `chunked` then `x` — lenient "any line contains chunked" leaves
    `GET /admin...`; last-wins strict exact-`chunked` falls back to CL and
    leaves a *different* boundary. Same bytes, disagreeing leftovers.
- HTTP/2 end-to-end is immune to classic CL/TE smuggling because length is in
  the framing layer. **HTTP/2 downgrade** (H2 edge → H1 back-end) reintroduces
  it: the front-end trusts H2 DATA length while the back-end trusts a
  rewritten CL or a leaked TE (`H2.CL` / `H2.TE`). Strip connection-specific
  headers (`transfer-encoding`, `upgrade`, …), reject mismatched
  `content-length` versus DATA length, never forward attacker CL/TE into the
  downgraded request—regenerate length metadata yourself. Prefer H2 upstream.
- **CL.0 / client-side desync**: assuming GET/HEAD/OPTIONS never have a body
  (or stopping at headers when CL is nonzero) leaves body bytes for the next
  parse. PortSwigger's browser-powered desync work shows fully
  browser-compatible requests can poison connections without malformed TE.
  Never assume "this method has no body."
- Impact is hop-dependent: bypass front-end ACLs / WAFs, poison shared caches
  (see also cache-poisoning research), capture or rewrite other users'
  requests/responses, hijack sessions, or reach internal routes. Closing the
  desync class removes a whole exploit tree; patching one gadget does not.
- Measured framing lab (Python 3.13 stdlib, the author's own, files not
  included): five checks passed — CL.TE leftover `SMUGGLED`, TE.CL leftover
  starts `SMUGGLED`, reject-both+close clears leftover, TE.TE dual-header
  leftovers disagree, connection-reuse concatenates leftover onto the next
  request start line.

## Method

1. Inventory the chain. For each hop record: HTTP/1.1 vs HTTP/2, whether it
   accepts TE on requests, duplicate-header / obs-fold / whitespace tolerance,
   keep-alive / connection pooling to the next hop, and whether it downgrades
   H2→H1. Draw which parser is front-end vs back-end for each pooled socket.
2. Prefer architectural immunity: HTTP/2 (or HTTP/3) **end-to-end** with no
   H1 rewrite. If a hop must speak H1 upstream, treat downgrade as a trust
   boundary with explicit validation.
3. Normalize at the front-end; reject at the back-end. Front-end: strip or
   refuse ambiguous messages (dual CL+TE, multiple CL with unequal values,
   obfuscated TE, obs-fold, bare CR tricks, newlines in rewritten headers).
   Back-end: if anything ambiguous remains, respond 400 and **close** the
   connection (RFC 9112 §6.1). Do not keep reading the next request on that
   socket.
4. On H2→H1 downgrade: regenerate `Content-Length` from the H2 DATA length;
   strip inbound `Transfer-Encoding` / connection-specific headers; reject
   requests where declared `content-length` ≠ DATA length; reject embedded
   CRLF / colon-in-name / space-in-method before writing H1.
5. Body discipline: always frame with an explicit length rule; do not infer
   "no body" from the method alone. For proxies, read and forward bodies
   according to the chosen rule before multiplexing the next request.
6. Connection reuse: if normalization is incomplete or third-party hops are
   opaque, disable upstream keep-alive (or use one request per connection)
   until fixed. Disabling reuse mitigates many classic desyncs but not all
   tunnelling cases—still fix framing.
7. Prove with the real chain (or a lab that mirrors each hop's preference).
   Minimum probes: (1) CL.TE dual-header timing/leftover; (2) TE.CL; (3) TE
   obfuscation / duplicate TE matrix; (4) H2 downgrade with injected CL or TE
   if H2 is on the edge; (5) method+CL body on "bodyless" methods (CL.0).
   Assert ambiguous requests are rejected with connection close and that
   keep-alive pools never show cross-request prefixing.
8. Lock in CI / gateway config tests for dual-header rejection, and re-test
   after proxy, CDN, or language runtime upgrades (parser leniency changes).

## Failure modes

- "We speak HTTP/2 at the edge" while still downgrading to HTTP/1.1 upstream
  without regenerating length headers (H2.CL / H2.TE remain open).
- Accepting dual CL+TE "because RFC says TE wins" but **keeping the
  connection open** (violates the MUST close in RFC 9112 §6.1).
- Normalizing only on the front-end while a second internal proxy reintroduces
  ambiguity toward the app.
- Filtering the string `Transfer-Encoding: chunked` case-sensitively and
  missing obfuscations (extra spaces, tabs, duplicate headers, `chunked,`
  cousins).
- Assuming GET/HEAD cannot carry a body (CL.0 / client-side desync).
- Disabling TE support on one hop only, forcing CL everywhere, without
  rejecting dual-header messages that still disagree across a remaining TE
  hop.
- Treating "safe" because the WAF sees one request while the app sees two (the
  WAF was the front-end that was desynced around).
- Closing the ticket after blocking one smuggled path gadget without fixing
  framing—next gadget reuses the same desync.

## References

Primary sources and measured tables: `references/request-smuggling-tables.md`
(RFC 9112 §6.1 / §6.3 / §11.2, PortSwigger Academy and Kettle desync / HTTP/2
research, CWE-444, local framing lab results).
