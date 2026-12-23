---
name: benchmark-json-parsers-before-hardening-hot-paths
description: "use this when adding strict JSON validation (duplicate-key checks, depth/size limits, custom character scanners) to a latency-sensitive cache or index loader and needing to measure cold-start impact on real payload sizes before merging. Not for designing JSON Schema specifications."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, performance, json, benchmarking, security, python"
  example-task: "You want to harden a 3 MB cached index.json loader with a custom Python strict JSON scanner, but need to verify it does not regress CLI cold-start by 10x."
---
# Benchmark strict JSON parsers before hardening hot-path loaders

## When to use / not
- Use whenever replacing a fast native/compiled parser (such as Python's C-accelerated `json.loads` or Rust's `serde_json` crate) with a stricter custom validator on a hot path.
- Not for tiny (<50 KB) untrusted user config files where a few milliseconds of extra strict parsing is negligible.

## Steps
1. **Separate threat models clearly:** untrusted small external configs (e.g., user manifests, API inputs) deserve strict upfront character/duplicate-key validation, whereas multi-megabyte locally generated cache/index files on a CLI hot path have tight cold-start budgets.
2. Benchmark on a **real production-sized payload** (not a 10-line fixture) comparing **equivalent rejection rules** across parsers, reporting **cold and warm runs separately** with median and p95 wall time (`time.perf_counter()` in Python, `hyperfine` for CLI binaries).
3. Compare **(A) native C/compiled `json.loads` + linear post-parse schema validation** against **(B) pure-language character-by-character strict parsing**—pure Python scanners can easily run **5–15× slower** than C-backed `json.loads` on multi-megabyte files.
4. Protect native parsing safely: open the file once and read at most **`max_bytes + 1` bytes** (avoiding TOCTOU `stat()` races), reject oversized reads, catch `(OSError, ValueError, RecursionError)`, and run a single linear `O(n)` type/key/bounds and finite-number validation pass over the decoded object.
5. For untrusted inputs where duplicate keys or non-finite floats matter, use `parse_constant` plus a post-parse `math.isfinite()` check (Python's `json.loads` still parses overflowing literals like `1e400` as `inf` despite `parse_constant`), and use `object_pairs_hook` only on small payloads or delegate to a compiled parser (e.g., Rust `serde_json` extension) on hot paths.
6. Record exact before/after latency numbers (ms + payload MB) in the PR or commit note so future contributors do not unknowingly re-introduce a 10× slowdown.

## Pitfalls
- Testing a custom strict parser only on 1 KB fixtures in unit tests and shipping a 100 ms CLI cold-start regression on 3 MB real caches.
- Skipping `st_size` bounds before `read_text()`, leaving memory exhaustion open on corrupt/huge files.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
