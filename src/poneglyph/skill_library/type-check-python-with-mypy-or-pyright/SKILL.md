---
name: type-check-python-with-mypy-or-pyright
description: "Use this when adding static type checking to Python code with mypy or pyright. Covers gradual adoption per module, strictness flags, typing third-party libraries (stubs), Protocols, TypedDict, overloads, common false positives, and CI integration."
metadata:
  version: "1.0.0"
  tags: "python-typing, mypy, pyright, type-hints, static-analysis, protocols, typeddict"
  example-task: "Add type checking to our 80k-line Python service without fixing 5000 errors at once, and make new code strict."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Type check python with mypy or pyright

## Decision table

| Situation | Do |
| --- | --- |
| Existing codebase | start with default checks, per-module overrides to ignore legacy, strict for new packages |
| Missing library types | install types-* stubs or ignore_missing_imports per module |
| Duck-typed interfaces | typing.Protocol instead of ABCs |
| Dict-shaped data from JSON | TypedDict or dataclasses/pydantic at boundaries |

## Commands and code

```toml
[tool.mypy]
python_version = "3.12"
warn_unused_ignores = true
[[tool.mypy.overrides]]
module = ["acme.billing.*"]
strict = true
[[tool.mypy.overrides]]
module = ["legacy.*"]
ignore_errors = true
# pyright: [tool.pyright] typeCheckingMode = "standard"
```

## Pitfalls

- Unannotated functions are not checked by mypy by default (check_untyped_defs).
- Any spreads silently; reveal_type() and --warn-return-any find leaks.
- # type: ignore without an error code hides future errors; use ignore[code].
- mypy and pyright disagree on edge cases; pick one for CI.
