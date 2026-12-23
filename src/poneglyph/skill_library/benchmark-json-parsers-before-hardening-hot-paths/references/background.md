# Benchmark strict JSON parsers before hardening hot-path loaders: background

## Notes
Security hardening and low latency are compatible when you combine a fast C/native decoder, an upfront byte-size cap, and a linear post-parse schema check.

## Result format
Benchmark table (payload size, parser A vs. B median/p95 ms) + chosen parser/validator design + regression test.

## Failure cases
- Corrupt or deeply nested cache file triggers `RecursionError` or `MemoryError`: catch cleanly, treat the cache as invalid, and rebuild from source.
- Strict duplicate-key detection is legally/security required on large files: switch to a compiled streaming/strict parser instead of an interpreted character loop.

## Sources (checked 2026-12-23)
- Python Official Documentation, `json` module (`parse_constant`, `object_pairs_hook`, C `_json` accelerator) (https://docs.python.org/3/library/json.html)
- Rust `serde_json` Crate Documentation (https://docs.rs/serde_json/latest/serde_json/)
