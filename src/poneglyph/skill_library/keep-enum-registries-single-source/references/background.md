# Keep enum registries single-source: background

## Notes
Exhaustive compiler checks plus one ALL-slice contract test make forgotten updates fail immediately at build or test time.

## Result format
Single ALL registry location, list of consumers wired to it, removed duplicate arrays and passing contract test result.

## Failure cases
- Legacy external API expects a deprecated alias: map the alias inside the single parser only, keeping schema/help output clean with canonical names.
- Cross-language schema generated outside the compiler: export the schema from the single source (or add a CI drift test comparing generated JSON against a snapshot).

## Sources (checked 2026-12-22)
- Rust Reference exhaustive match & enum patterns (doc.rust-lang.org/reference)
- TypeScript Handbook exhaustiveness checking with never (typescriptlang.org/docs)
