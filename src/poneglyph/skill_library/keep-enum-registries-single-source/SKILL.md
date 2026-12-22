---
name: keep-enum-registries-single-source
description: "use this when adding or maintaining a set of known variants (parsers, formats, subcommands, plugins, schema types) across CLI flags, string parsing, health checks and machine-readable schemas so lists never silently drift apart. Not for dynamic runtime plugin marketplaces or database lookup tables."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, architecture, enums, refactoring, reliability"
  example-task: "Consolidate duplicated format name lists in CLI help, FromStr parsing, doctor checks and JSON schemas into one canonical ALL registry guarded by tests."
---
# Keep enum registries single-source

## When to use / not
- Use in typed codebases (Rust, TypeScript, Go, Python) where the same finite variant set appears in CLI parsing, docs, diagnostics and API/tool schemas.
- Not for user-defined arbitrary string tags or multi-tenant dynamic database enums.

## Steps
1. Derive the authoritative registry directly from the enum (e.g. compiler-derived/macro `EnumIter`, `Object.values`/satisfies exhaustive record, or Python `list(MyEnum)`)—or, where manual listing is unavoidable, enforce an independent exhaustive set-equality check (exhaustive match + set equality against every enum member, since iterating only listed members misses omitted variants).
2. Derive or iterate every downstream consumer from that single list: help/usage text, validation error messages ("expected one of ..."), doctor/diagnostic probes, JSON/MCP schema enum arrays, and dispatch mappings (using exhaustive match/switch with no wildcard default arm).
3. Handle canonical aliases and normalization in one shared parser function rather than duplicating case-insensitive string compares across modules.
4. Add a compact contract test asserting that (a) every variant in ALL parses back cleanly via the string parser, (b) every entry appears in the exported schema enum, and (c) CLI/docs count matches ALL.length.
5. Pair the registry check in CI with doc-warning gates (e.g. strict doc build / lint) and shell-syntax checks (sh -n) for any companion installer scripts mentioning the variants.

## Pitfalls
- Adding a new variant to the parser while leaving a hardcoded array in the doctor command or JSON schema: breaks silently until a user hits it.
- Using a catch-all _ => default arm inside variant dispatch: hides missed variants when the enum grows.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
