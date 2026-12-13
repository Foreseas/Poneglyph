---
name: enforce-data-invariants
description: "Stop a bad-value bug class from recurring: name the invariant, parse untrusted input once at the boundary into a type that carries it, push the precise type through signatures, back it with a database constraint, and add guards only where distinct risks remain (bypass paths, irreversible side effects, test setup). Use when an empty, malformed or out-of-range value caused damage, when checks are sprinkled everywhere, or when designing validation for requests, CLI args, env vars, files or messages. Gives the traps models usually miss: an empty path resolving to the current directory, empty versus unset env vars, lax coercion in Pydantic v2 and z.coerce, parseInt prefixes, JSON integers beyond 2^53, and constraints the ORM bypasses."
metadata:
  version: "1.0.1"
  tags: "validation, parsing, invariants, type-driven-design, defense-in-depth, input-validation, smart-constructor, guards, hardening, shotgun-parsing, parse-dont-validate, pydantic, zod, branded-types, newtype, check-constraint"
  requires: "code-reading"
  example-task: "An empty project path slipped through and a test ran git init in the repository root; fix it so this cannot happen again without sprinkling checks everywhere."
  resources: "references/layer-map.md, references/background.md"
  status: "unverified"
  verified-by: "previous library text (parse, don't validate); language behaviour from general knowledge of Python pathlib/os, Node path, Pydantic v2 and Zod docs, not re-read in this pass"
  not-checked: "exact Pydantic and Zod minor-version behaviour"
---

# Enforce data invariants

Inputs: the harmful operation and the bad value, every path the value can
take from creation to use, the languages and validation libraries in use,
and the storage layer. Output: the named invariant, the boundary parser and
type, the signature changes, a storage constraint, residual guards, tests.

## Decision rules

- Name the invariant in domain terms (path is non-empty, absolute, an existing directory inside the workspace; amount is a positive integer of cents). Fix at the origin of the bad value, not at the symptom.
- Parse once at the boundary (request, CLI, env var, file, message, DB row, test fixture) into a precise type with a smart constructor; downstream code accepts only that type and drops its own re-checks.
- Empty paths are dangerous: Python `Path("")` is `Path(".")` and Node `path.resolve("")` is the current directory, so an empty value silently targets the repository or working dir. Reject empty and relative paths explicitly, resolve, then check containment.
- Env vars: set-but-empty is not unset (`os.environ.get("X", default)` returns `""` when X is empty). Treat empty as missing or as an error, deliberately.
- Lax coercion: Pydantic v2 lax mode turns `"123"` into 123 and accepts some truthy strings for bools; use strict types or `strict=True` where the source must already be typed. Zod `z.coerce.number()` turns `""` into 0; `z.string()` accepts `""` unless `.min(1)`.
- Number parsing: JavaScript `parseInt("12abc")` is 12 and `Number("")` is 0; JSON integers above 2^53 lose precision in JavaScript, so ids travel as strings.
- Back the invariant in storage: NOT NULL, CHECK, UNIQUE, foreign keys. ORMs bypass model validation in bulk updates, raw SQL and migrations; the database constraint is the only check every writer meets.
- Keep extra guards only for distinct risks: irreversible operations (delete, git init, payment) re-assert cheaply right before acting; test setup goes through the same parser as production.
- Do not let a second copy of the raw value travel next to the parsed one; it will be used by accident.

## Method

1. Name the invariant; trace the bad value back hop by hop to where it was created.
2. Choose the boundary and the representation (dedicated type, value object, schema returning typed output); map layers with [layer map](references/layer-map.md).
3. Change signatures to require the type; follow compiler errors up to the creation sites; delete redundant checks.
4. Add the database constraint (NOT VALID then VALIDATE on large tables) and a final guard before irreversible effects.
5. Test: the original bad value, empty, whitespace, relative, out-of-range and coercion cases are rejected at the boundary; no path reaches the effect without the type.

Background: [background](references/background.md).

## Boundaries

Path traversal attacks: path traversal skill. Unicode normalization: text
and Unicode skill. Money values: money and decimals skill. Done when the bad
value cannot be constructed past the boundary and storage rejects it too.
