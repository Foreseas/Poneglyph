# Write fuzz tests for parsers and decoders: background

## Notes
Fuzzing shines at weird boundary combos humans never hand-write—truncated multibyte UTF-8, negative zero, duplicate keys and integer overflow edges.

## Result format
Harness path, fuzzer tool/command, corpus size, runtime/execs-per-sec, minimized reproducers turned into unit tests and fixed bugs.

## Failure cases
- Very slow exec/sec (<100/s): remove logging, filesystem I/O and unnecessary allocations inside the fuzz loop, or pre-initialize immutable lookup tables once outside.
- Non-deterministic crash fails to reproduce: remove random seeds, wall-clock calls and shared mutable global state from the harness.

## Sources (checked 2026-12-22)
- Go native fuzzing documentation (go.dev/doc/security/fuzz)
- Rust Fuzz Book / cargo-fuzz & Google OSS-Fuzz guidelines (rust-fuzz.github.io/book)
