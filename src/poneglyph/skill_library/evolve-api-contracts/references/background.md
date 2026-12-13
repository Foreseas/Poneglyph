# Evolve API contracts: background

Longer explanation kept from the previous version of this skill (1.0.0). The SKILL.md rules take precedence where they differ.

Use when a change touches an interface that other code depends on and that
you cannot redeploy in lockstep: a public or partner HTTP API, a gRPC or
other RPC service, an SDK, webhook payloads, events on a broker, messages
in a queue, files or records that other programs read later, or a GraphQL
schema. Also use when reviewing a pull request that edits an OpenAPI,
protobuf, Avro, JSON Schema or GraphQL definition, when a "harmless"
release broke a client, or when deciding whether and how to cut a new API
version. Inputs are the current and proposed contract, who produces and
who consumes it (including old mobile builds, partners, replaying
consumers and stored data), how strictly each consumer parses, how fast
each side can be upgraded and rolled back, and any usage telemetry.
Produce a per-change compatibility classification, the safe rewrite for
every breaking change, the deploy and upgrade order, consumer contract
tests and automated schema checks in CI, and a deprecation and retirement
plan with dates and exit criteria.

## Knowledge that changes decisions

A contract is everything a consumer can observe, not just the schema.
Google's AIP-180 separates three kinds of compatibility: source (code
written against the old version still compiles against new generated code
or SDKs), wire (old and new parties still serialize and deserialize each
other correctly) and semantic (old code still gets what a reasonable
developer expects). Hyrum's law adds that with enough users every
observable behaviour, documented or not, is depended on by someone:
ordering of list results, error texts, field presence, ID length and
format, latency, and which defaults the server fills in. A change can pass
every schema check and still be breaking.

Compatibility has a direction. Backward compatible means a new reader can
read what an old writer produced; forward compatible means an old reader
can read what a new writer produces. For request and response APIs the
server must accept requests from old clients (backward on requests) and
old clients must survive new responses (forward on responses). For events
and stored data, readers meet data written long ago (replay, retention,
backfills, rewinding a consumer), so compatibility must hold against all
retained versions, not only the previous one; this is the transitive mode
in schema registries. Confluent's rules make the consequence explicit:
the compatibility mode dictates upgrade order. Backward means upgrade
consumers first; forward means upgrade producers first and make sure old
data is no longer read; full means either side can go first. Clients and
servers are never upgraded at the same moment and either side can be
rolled back (protobuf best practices), so every intermediate deploy state,
including a rollback of the newer side, must be compatible.

What is safe to change depends on how readers parse. Adding an optional
field whose absence keeps the old behaviour is safe for tolerant readers
that ignore unknown fields (the must-ignore pattern) and breaking for
strict ones: closed JSON Schemas with additionalProperties false,
deserializers configured to fail on unknown properties, full-document XSD
validation, or generated clients that reject extra enum values. Ian
Robinson's consumer-driven contracts generalise this: consumers should
validate only the subset they use, and the provider can only evolve
safely if it knows those subsets, so each consumer expresses its
expectations as tests that the provider runs in its own build.

Breaking changes in disguise, from AIP-180, protobuf and Stripe practice:
renaming anything is remove plus add; changing a field's type breaks
generated code even when the wire format tolerates it, and repeated to
scalar silently loses data; adding a required request field rejects old
clients; changing a default value or whether defaults are serialized
changes behaviour for every client that omits or tests presence of the
field; changing the format or construction of a value (IPv4 to IPv6,
longer IDs, higher string length limits) breaks clients that parse,
store or validate it; tightening validation rejects requests that used to
succeed; adding pagination later with a smaller default page silently
truncates old clients' results; new enum values in responses break
exhaustive switches unless the enum is documented as open and has a zero
UNSPECIFIED value; moving fields into or out of a oneof breaks generated
code; and reusing a deleted protobuf field number or name corrupts
messages still in logs, caches or old binaries, so deleted numbers and
names are reserved forever. Protobuf JSON encoding uses field names, so a
rename that is wire safe in binary breaks JSON clients.

The safe pattern is the same expand and contract used for database
schemas, applied to the contract: add the new element alongside the old,
make the provider populate and accept both (keeping old output fields
populated even when redundant), move consumers over, measure that the old
element is no longer used, signal deprecation, and remove it only at a
new major version or once observed usage is zero for the agreed window.
When a breaking change is unavoidable, Stripe's model keeps its cost
fixed: small dated versions, each client pinned to the version it first
used and able to override per request, and each breaking change written
as a self-contained transformation that is applied backwards from the
current shape to the client's pinned version, so core code only knows
the newest shape. Changes with side effects beyond the response shape
cannot be encapsulated this way and should be rare. Big-bang v2
redesigns strand users on v1 and double maintenance; reserve them for
real redesigns, and keep resource names valid across versions.

Deprecation is a signal, not a behaviour change. RFC 9745 defines a
Deprecation response header carrying the date and a Link with
rel="deprecation" pointing at migration documentation; RFC 8594's Sunset
header announces when the resource stops working and must not be earlier
than the deprecation date. Combine them with changelog entries, SDK
compile-time deprecation, direct contact with the clients that telemetry
shows are still calling, and scheduled short brownouts before removal so
stragglers fail loudly while rollback is still trivial.

Machine checks catch structural breaks only. Run a schema diff in CI
against the last released contract, and for events against every
retained version: buf breaking for protobuf (FILE or PACKAGE protect
generated code and are the right default when you ship protos or SDKs to
clients you do not control; WIRE_JSON is the minimum when any JSON
transcoding is involved; WIRE only when all readers use binary), schema
registry compatibility checks at the transitive level for topics that
are replayed, and an OpenAPI or GraphQL schema diff for HTTP APIs.
Semantic breaks need review and consumer contract tests.

## Method

1. Inventory consumers and their constraints: who calls or reads the
   contract, how strictly they parse, how long old versions live (mobile
   builds, partner release cycles, retained topics, stored files) and
   whether you can redeploy them. If you control and deploy every
   consumer atomically, say so and relax the rules accordingly.
2. Diff old and new contract and classify each change for source, wire
   and semantic compatibility using
   [the change classification](change-classification.md).
   Include behaviour changes that do not show in the schema: defaults,
   ordering, validation, error codes, value formats, page sizes, limits.
3. Rewrite every breaking change as additive steps: new field or endpoint
   alongside the old, both accepted on input and both populated on
   output, conflicts between old and new inputs given a defined rule, new
   enum values only where consumers are known to handle unknown values,
   reserved numbers and names for anything deleted.
4. Pick the compatibility direction per channel (requests, responses,
   events, stored data) and derive the deploy order, including what
   happens when the newest side rolls back. For events, require
   transitive compatibility over the retention window or move the
   incompatible shape to a new topic or event type.
5. Make readers tolerant where you own them: ignore unknown fields, keep
   an explicit branch for unknown enum values, validate only what the
   code uses at the boundary, and never key caches on serialized bytes.
6. Add consumer contract tests that express what each known consumer
   relies on and run them in the provider's CI, and add the structural
   schema-diff gate against released and retained versions.
7. Instrument usage of every element scheduled for removal: per endpoint,
   field, enum value, version and client identity.
8. If a breaking change remains, decide between a dated version with
   backward transformations and a new major version, and write the
   migration guide before shipping.
9. Retire in stages: announce with Deprecation, Link and Sunset headers
   and changelog, contact remaining callers from telemetry, run
   brownouts, remove only after usage stays at zero or the sunset date
   passes, and keep reserved identifiers forever.

## Boundaries and failure modes

Common failures are renaming or retyping a field in place because the
serializer still parses it; adding a field that strict consumers reject;
assuming client and server deploy together and forgetting rollback;
checking compatibility only against the previous schema while consumers
replay older data; adding enum values that crash exhaustive matching in
old clients; changing defaults, value formats or how absent fields are
serialized inside a version; adding pagination or limits that silently
truncate; reusing deleted protobuf numbers or names; removing a
deprecated element because the deadline passed without checking usage;
deprecating without telling the clients who still call it; reusing API
messages as storage records so storage changes leak to clients; version
checks sprinkled through core logic instead of encapsulated
transformations; and trusting a green schema diff to prove the change is
safe.

Changing database tables and data under live traffic belongs to the
live-schema-migration skill. Publishing events reliably belongs to the
transactional-outbox skill and staging the release itself to the
progressive-rollout skill. Parsing untrusted input into domain types
belongs to the data-invariant skill; this skill decides how much of a
message a reader should insist on. Choosing between REST, gRPC and
GraphQL, API style guides and naming conventions are out of scope.

Completion means every change is classified and every breaking one is
rewritten additively or isolated in a new version with a migration guide;
the deploy order is written down and safe under rollback; readers you own
tolerate unknown fields and enum values; consumer contract tests and a
schema-diff gate run in CI against released and retained versions;
usage of everything scheduled for removal is measured; and retirement
has announced dates, deprecation signals and a zero-usage exit criterion.
