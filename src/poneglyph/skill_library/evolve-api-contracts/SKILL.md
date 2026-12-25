---
name: evolve-api-contracts
description: "Change a public or shared API, RPC interface, event or message schema without breaking consumers you do not deploy: classify every change for source, wire and semantic compatibility, pick the compatibility direction and the upgrade order it implies, add alongside then retire instead of renaming or retyping, and gate it with schema diff checks and consumer tests in CI. Use for OpenAPI, protobuf/gRPC, Avro or JSON Schema events, GraphQL, webhooks and SDKs, or when a harmless release broke a client. Gives the rules models usually miss: new enum values break strict generated clients, reserved protobuf numbers, Avro defaults, Schema Registry BACKWARD means consumers first, buf, oasdiff and GraphQL Inspector commands, Deprecation and Sunset headers."
metadata:
  version: "1.0.2"
  tags: "api-evolution, api-compatibility, backward-compatibility, backwards-compatible, forward-compatibility, breaking-change, breaking-api-change, non-breaking-change, api-versioning, versioning-strategy, date-based-versioning, rolling-versions, version-pinning, version-change-module, v1-v2, major-version, deprecation, deprecate-field, deprecation-header, sunset-header, sunset-date, brownout, api-retirement, remove-field, rename-field, change-field-type, add-required-field, new-enum-value, unknown-enum, open-enum, unspecified-enum, default-value-change, field-presence, hyrums-law, implicit-contract, tolerant-reader, must-ignore, robustness-principle, unknown-fields, additionalproperties, strict-deserialization, consumer-driven-contracts, contract-testing, pact, provider-contract, protobuf, proto-reserved, field-number-reuse, buf-breaking, grpc, openapi, openapi-diff, json-api, rest-api, graphql-deprecation, avro, json-schema, schema-registry, schema-evolution, event-schema, message-schema, kafka-schema, compatibility-mode, backward-transitive, full-transitive, upgrade-order, producer-consumer-skew, version-skew, client-server-skew, mobile-clients-old-versions, sdk-compatibility, webhook-payload-change, pagination-added-later, api-review, buf-breaking, oasdiff, graphql-inspector, schema-registry, deprecation-header, sunset-header"
  requires: "code-reading, test-execution"
  example-task: "We want to replace the boolean verified field on bank accounts with a status enum, rename customer_name to name and add pagination to the list endpoint, but mobile apps from last year and partner integrations still call the API and consume our webhooks. Plan and implement the change without breaking any of them."
  resources: "references/change-classification.md, references/background.md"
  status: "verified"
  verified-by: "compared the decision rules, change table, compatibility modes, upgrade order, deprecation headers and CI commands against Google AIP-180, protobuf.dev best practices, the buf breaking rules and CLI reference, Confluent schema evolution, the oasdiff and GraphQL Inspector docs, RFC 9745, RFC 8594, Stripe API versioning, Ian Robinson's consumer-driven contracts and hyrumslaw.com"
  sources-checked: "2026-12-25"
  basis: "previous library text (AIP-180, Hyrum's law, Stripe versioning)"
  not-checked: "the commands were not executed; which generated clients (Swift, Kotlin, Java, TypeScript) reject unknown enum values, and the brownout and zero-usage rules, are engineering practice rather than statements of the cited sources"
---

# Evolve API contracts

Inputs: current and proposed contract, every producer and consumer (old
mobile builds, partners, replaying consumers, stored data), how strictly each
parses, how fast each side upgrades and rolls back, usage telemetry. Output:
per-change classification, safe rewrites, upgrade order, CI checks, consumer
tests, and a dated deprecation plan.

## Decision rules

- A contract is everything observable (Hyrum's law): field presence, ordering, error codes and texts, id formats, defaults, latency. A schema-clean diff can still break clients.
- Never rename or retype in place: add the new field or endpoint alongside, dual-write or dual-serve, migrate consumers with telemetry, then retire.
- Adding an enum value is breaking for generated clients with strict enums (Swift, Kotlin, Java, TypeScript unions) and for exhaustive switches; document unknown-value handling up front and add values only with consumer readiness.
- Protobuf: never reuse or renumber a field; mark removed numbers and names `reserved`; changing a field's type or cardinality is breaking even when the wire format tolerates it; renaming changes JSON transcoding names.
- Avro and Schema Registry: BACKWARD (the Confluent default) means new readers read old data, so an added field needs a default, removing a field is allowed, and consumers upgrade first. FORWARD means old readers read new data, so a removed field must have had a default, adding a field is allowed, and producers upgrade first. FULL needs the default in both cases and allows either order. Use the *_TRANSITIVE modes when consumers replay old data.
- Tightening is breaking: new required request fields, narrower validation, smaller limits, new error codes for previously accepted input. Loosening responses (new optional fields) is fine only if clients ignore unknown fields; verify they do.
- Pagination, sorting and default page size are contract: adding pagination to a list that returned everything breaks clients that never asked for page two.
- Versioning: prefer additive evolution; when a break is unavoidable, a new version or date-based version with a translation layer, never a silent change.
- Deprecate with dates: `Deprecation` header (RFC 9745) and `Sunset` header (RFC 8594), changelog, direct notice to known consumers, and telemetry showing zero use before removal.

## CI checks

- protobuf: `buf breaking --against '.git#branch=main'`
- OpenAPI: `oasdiff breaking --fail-on ERR base.yaml revision.yaml` (without `--fail-on` it only reports and the build stays green; `--fail-on WARN` also stops on changes it cannot confirm)
- GraphQL: `graphql-inspector diff old.graphql new.graphql`
- Events: Schema Registry compatibility check in CI before deploy
- Consumer-driven contract tests (for example Pact) for the consumers you know

## Method

1. List every change and classify it with [change classification](references/change-classification.md).
2. Rewrite each breaking change as add, migrate, retire; decide the upgrade order from the compatibility direction.
3. Add the CI diff checks and consumer tests; run old client fixtures against the new server.
4. Ship, watch usage of old fields or versions, deprecate with dates, retire at zero usage.

Background on compatibility kinds and disguised breaks: [background](references/background.md).

## Boundaries

Database columns behind the API: live schema migration skill. Pagination
design: keyset cursors skill. Webhook delivery: webhooks skill. Done when
every change is classified, breaking ones are add-migrate-retire, and CI
blocks new breaks.
