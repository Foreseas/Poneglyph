# Skill package contract, v1

This contract is for agent integrations and skill authors. The consuming LLM
selects and loads skills from the person's task; the person does not navigate
the catalog or need to know its skill IDs. MCP is the primary agent interface.
CLI and Markdown access support hosts, diagnostics, and package maintenance.

Each immediate child directory is a skill named by its stable, lowercase,
hyphenated ID. It contains `SKILL.md` and any resources it needs. The skill browser
works with any LLM host that can consume MCP, CLI JSON, or Markdown.

```text
skill-root/
  prevent-database-race-conditions/
    SKILL.md
    references/
      race-tables.md
```

## Entry point

```markdown
---
name: prevent-database-race-conditions
description: Choose the narrowest database mechanism that closes a concurrent-write anomaly.
metadata:
  version: "1.0.0"
  tags: "concurrency, debugging"
  requires: "code-reading"
  example-task: "Two checkouts both purchase the last item."
  resources: "references/race-tables.md"
---

# Prevent database race conditions

Include the inputs, expected outcome, essential knowledge, method, examples,
limitations, and observable completion criteria needed for this task.

Read [race tables](references/race-tables.md) for the anomaly-to-fix matrix.
```

Required fields are `name`, `description`, and `metadata.version`. Names must match
their directory and have at most 64 characters. Descriptions contain 1..1024
characters. Versions use numeric `major.minor.patch`. Optional top-level fields
are `license`, `compatibility`, and `allowed-tools`; the last is descriptive only
and never an execution permission. Poneglyph-specific fields stay in `metadata`.

The dependency-free v1 parser supports single-line plain or quoted scalar values
and one flat `metadata` mapping indented with exactly two spaces. Double-quoted
values use JSON string escaping; single-quoted values escape an apostrophe by
doubling it. Quote values containing a colon followed by a space or an inline
comment marker. Full YAML, folded/multiline values, arrays, anchors, and nested
mappings are not supported. This is a documented authoring subset, not a general
importer for all third-party skill formats.

`tags`, `requires`, and `resources` are comma-separated strings; omit them or use
`""` when empty. List the skill's own topic or abbreviation as the first tag (for
example `ssrf`, `xss`, or `jwt`), not a generic tag such as `frontend`: search
gives a bonus to a match in the id or the first tag, so reordering tags changes
the ranking. `example-task` is one representative natural-language request.
Requirements are capability labels assessed by the calling host, not tool names
that Poneglyph assumes exist. For example, `code-reading` can be satisfied by files
already supplied in context or by a suitable repository tool. A host without the
required capability should obtain the missing input or choose another approach.

Every supporting file must be declared once in `metadata.resources` using its
exact package-relative POSIX path. Missing and undeclared files are errors. Link
resources from the skill body and explain when they help. Core instructions must
be usable without opening every reference. Scripts and
binary assets can be packaged as resources, but Poneglyph only returns their data.
Text resources use UTF-8; binary resources are returned as base64 in JSON.

When a skill has a section `## When to use / not`, its last point says what the skill is not for, and says so in its first words: "Not for
...", "Not when ...", "Never ...". "You are pricing software subscriptions." after "You are pricing handmade goods." reads like a second reason to
use the skill. `poneglyph lint` reports such a point as `exclusion-unmarked`.

## Being found

The search knows a bundled skill by its id, title, tags, description and by curated phrases: how a person asks for the task, not a translation of its title.
For a new skill add three to five to `src/poneglyph/data/synonyms-en.json` and as many to `synonyms-de.json` ("smoke alarm chirps", "Rauchmelder piept"); a phrase has at
most five words. If another skill covers the same task, add both to a group in `overlaps.json`, so that they are shown together instead of competing. Give the
skill a topic through its tags (`poneglyph categories --topics`). Then check it: `poneglyph find "<how someone would ask>"`.

## Discovery and loading

`skill_list` and `skill_search` return metadata only. Search weights names, tags,
descriptions, example tasks, and core text, and a match in the id or the first tag
earns a bonus; supporting resource contents are not searched. `skill_open(id, fingerprint)` returns `SKILL.md` content and a resource
inventory. `skill_open(id, fingerprint, resource)` returns only the selected
resource content. CLI equivalents use `skills list`, `skills search`, and
`skills open`; `--format markdown` emits the raw UTF-8 entry point or text resource.

A SHA-256 package fingerprint covers every relative filename and exact file byte.
Pass it from discovery to every open call to detect package changes, including
reference changes without a version bump. Omitting it opens the current package.
Each request captures a fresh catalog; there is no persistent index to rebuild.
Pagination uses `offset` and `next_offset`; if `catalog_fingerprint` changes between
pages, restart browsing to avoid missing or repeating entries.

## Custom roots and validation

By default the browser loads bundled skills plus roots from
`PONEGLYPH_SKILL_ROOT`, separated by the OS path separator (`;` on Windows, `:` on
Unix). Each root contains skill folders. Repeated identical roots are deduplicated;
duplicate skill IDs across different roots are errors rather than silent overrides.
CLI `--root ROOT` replaces the default roots and may be repeated:

```sh
python -m poneglyph skills validate --root /path/to/my-skills
python -m poneglyph skills list --root /path/to/my-skills
```

MCP uses the environment configured for its server process. The browser never
installs skills into a client's native skill directory. Other hosts can consume
the same Markdown or JSON and decide how to apply it.

Validation checks metadata, identity, declared resource existence, regular files,
and package bounds. Links/reparse points are rejected. Limits are 256 KiB per file,
2 MiB and 64 files per package, 128 filesystem entries per package, and 5,000 skills
per catalog. Invalid configured packages return an error; callers can continue
their task without skill retrieval. Validation does not prove instruction quality,
check arbitrary Markdown link syntax, or attest that bundled scripts are safe.

## Authoring and maintenance

Choose a concrete task with a recognizable input and outcome. Include durable
knowledge that changes decisions, then the method that applies it. Move optional
depth into referenced files. Write representative discovery queries, check that
they select the skill, and exercise realistic tasks to judge usefulness. Structural
validation and retrieval tests alone do not prove better LLM outcomes.

Keep IDs stable and bump versions for published changes. Review the method,
knowledge, resource inventory, and requirements together. This first version serves
one current version per ID; it has no remote registry, dependency resolver, or
automatic updates. To retire a skill, remove its package from the served root and
update any consumers; old open requests then fail explicitly.

The bundled collection includes website design, responsive layout, UI polish,
interaction design, floating-label inputs, database race prevention, HTTP idempotency keys and retry-safe operations,
flaky-test stabilization, data-invariant enforcement, live schema migration, timeout and backoff design, regression bisection, performance profiling, cache invalidation, rate limiting, property-based testing, progressive rollouts, SLO alerting, distributed locks, transactional outbox, saga compensation, safe changes to legacy code, API contract evolution, time and time zones, crash-safe file writes, money and decimals, text and Unicode handling, keyset pagination, password storage and verification, webhook delivery and verification, regex denial-of-service prevention, database race prevention, JWT verification, object-level authorization, security code review, security hunt reasoning, OAuth authorization flows, prompt injection containment for LLM agents, GraphQL API hardening, untrusted upload and archive handling, cross-site scripting prevention, SQL injection prevention, SQL index and query plan tuning, cross-site request forgery prevention, OS command injection prevention, insecure deserialization prevention, server-side request forgery prevention, XML external entity attack prevention, server-side template injection prevention, prototype pollution prevention, HTTP request smuggling prevention, web cache poisoning and deception prevention, mass assignment prevention, path traversal prevention, secure CORS configuration, open redirect prevention, circuit breaker design, bulkhead isolation, HTTP idempotency keys, feature flag design (kill switches, toggle routers, local evaluation), request hedging / hedged requests (speculative duplicates before failure, p95 delay, tied-request cancel), and consistent hashing (hash ring with virtual nodes, rendezvous / HRW, jump hash, bounded loads, Maglev), and secure session management (session fixation regeneration, __Host- cookies, idle vs absolute timeouts, server-side revoke), and backpressure and bounded queues (Little's Law, utilisation knee, demand/credit flow control, CoDel and adaptive LIFO, Vegas-style in-flight limits), and passkey / WebAuthn authentication (challenge binding, origin+rpId validation, signCount for synced passkeys, UP vs UV, attestation trade-offs, credential mapping, recovery strength, conditional UI, related origins, cross-origin iframes), and secret rotation without downtime (dual-credential overlap, AWSPENDING/CURRENT/PREVIOUS stages, alternating DB users, JWKS kid overlap windows, envelope KEK re-wrap, reload-before-revoke), and multi-tenant data isolation (silo/bridge/pool partitioning, Postgres RLS ENABLE+FORCE, transaction-local tenant context via set_config(..., true)/SET LOCAL, USING+WITH CHECK, BYPASSRLS/SECURITY DEFINER pitfalls, pooled-connection tenant leaks), and graceful shutdown and health checks (connection draining, SIGTERM before SIGKILL, preStop vs EndpointSlice lag, terminationGracePeriodSeconds budget, readiness vs liveness vs startup, dependency-safe probes, ALB deregistration delay, Connection: close / HTTP/2 GOAWAY, queue stop-claim), and secure software supply chain (lockfiles and hash pinning, dependency confusion / scopes, install-script RCE, SLSA Build L1-L3 provenance, Sigstore/cosign keyless + Rekor, OIDC trusted publishing, Actions SHA pinning vs tags, pull_request_target pwn requests, xz-class signature limits, SBOM non-integrity), and dead-letter and poison-message handling (durable attempt/age budgets, permanent vs transient classification, bounded DLQ/quarantine sinks, Kafka poison-pill offset advance, FIFO quarantine vs halt, atomic relocate, safe rate-limited redrive), and change data capture (raw table CDC from WAL/binlog, consistent snapshot then stream handoff, delete tombstones for compacted topics, column filtering and masking, replication slot / WAL retention risk, replica identity for before-images, raw CDC versus transactional outbox for domain events), and leader election (avoid or shard the leader first, lease timing with LeaseDuration > RenewDeadline + RetryPeriod, takeover from locally observed record changes, work-coupled renewal and step-down, ReleaseOnCancel only after work stops, epoch/term fencing at resources, ZooKeeper predecessor watches, majority quorums instead of two-node STONITH, Raft randomized timeouts with PreVote and CheckQuorum, durable-before-announce hand-over), and read-after-write / session consistency over replicas (Terry session guarantees RYW/monotonic reads/writes-follow-reads/monotonic writes, LSN/GTID causal tokens and WAIT FOR / WAIT_FOR_EXECUTED_GTID_SET, sticky-primary windows, DynamoDB ConsistentRead and Cosmos Session, Aurora aurora_replica_read_consistency, cache-then-replica re-poison markers, async failover RPO for acknowledged writes), and shuffle sharding and cell-based architecture (k-of-N tenant shards with C(N,k) blast-radius math, retries confined to shard members, hypergeometric overlap and Kubernetes APF handSize/queues trade-offs, stable top-k vs hash-mod dealing, Infima bounded-overlap and zone-aware shards, cheap-identity floods, share-nothing cells behind a thin statically stable router, partition key / max cell size / override table, clone-catch-up-flip cell migration, shard-shrink read lookback, cell-by-cell deploy waves and AZ drains), and timing side-channel prevention (fixed-time compare for HMAC tags, API keys, session and CSRF tokens via hmac.compare_digest / crypto.timingSafeEqual / ConstantTimeCompare / MessageDigest.isEqual / hash_equals instead of early-exit ==, memcmp or Arrays.equals, length-oracle and dummy-work rules, secret-independent runtime, access patterns and division per Intel guidance and ASVS 11.2.4, Lucky Thirteen and KyberSlash lessons, vetted crypto over hand-rolled loops), and leaderless quorum replication (N/R/W choice with the R + W > N overlap rule and its availability cost, PBS staleness math for partial quorums, why strict quorums are still not linearizable, sloppy quorums and hinted handoff, last-write-wins lost updates under concurrency and clock skew versus version vectors, dotted version vectors, siblings, CRDT merges and hybrid logical clocks, read repair, Merkle-tree anti-entropy and tombstone gc_grace against resurrected deletes), and password reset and account recovery (reset links built from a configured base URL instead of Host / X-Forwarded-Host to stop reset poisoning, mail only to the stored verified address against array and Unicode-lookalike recipient bugs such as GitLab CVE-2023-7028 and Django CVE-2019-19844, CSPRNG tokens stored hashed and bound to one user and purpose with short lifetimes and atomic single use, Referer and link-scanner safe landing pages, enumeration-safe responses and timing, throttled short codes, no MFA bypass by auto-login, confirmed email changes, NIST SP 800-63B-4 recovery codes and notifications, and revoking sessions, sibling tokens and pending email changes after recovery), and subdomain takeover prevention (dangling CNAME/NS/MX/A to claimable SaaS or cloud hosts, EdOverflow can-i-take-over-xyz Vulnerable/Edge/Not-vulnerable fingerprints, OWASP WSTG-CONF-10 dig signals, Azure asuid TXT and DNS alias records, AWS delete-DNS-then-TTL-then-resource order for S3/CloudFront/Elastic Beanstalk and Route 53 dangling-delegation holds, GitHub Pages domain verification, Detectify NS-delegation and Pauley cloud-squatting IP reuse, plus cookie/OAuth/CSP/CORS/postMessage wildcard blast-radius amplifiers), clickjacking prevention (CSP frame-ancestors as the primary control with header-only delivery, no default-src fallback, every-ancestor checks and enforced-policy override of X-Frame-Options, X-Frame-Options DENY/SAMEORIGIN fallback with ALLOW-FROM fail-open and conflicting-value blocking, Report-Only rollout of partner allowlists, wildcard/scheme-source and sandboxed opaque-ancestor traps, nginx add_header inheritance and always for error pages, framework defaults, why frame busters and SameSite are not controls, DoubleClickjacking transaction authorization, Intersection Observer v2 click validation for embeddable widgets, DOM-based extension clickjacking, and Fetch Metadata Sec-Fetch-Dest checks), and Host header attack prevention (password reset and absolute-link poisoning via Host and X-Forwarded-Host with links pinned to a configured origin, absolute-form request lines, duplicate Host and junk-port tricks, routing-based SSRF and internal virtual-host exposure, Host-based authorization bypass, framework host trust and allow-lists for Django ALLOWED_HOSTS/USE_X_FORWARDED_HOST, Rack/Rails request.host and HostAuthorization, Express trust proxy, Laravel TrustProxies/TrustHosts, Spring ForwardedHeaderFilter and StrictHttpFirewall, ASP.NET Core AllowedHosts and ForwardedHeaders, and nginx default_server 444 with $host versus $http_host and forwarded-header overwrite), CR/LF and HTTP header injection prevention (response splitting, forged log lines, which runtimes and proxies refuse raw CR and LF), and reports that separate evidence from guesses (evidence per finding, confidence, what was not checked).
An agent can combine complementary skills for one task while loading each skill's
optional references only when needed.
