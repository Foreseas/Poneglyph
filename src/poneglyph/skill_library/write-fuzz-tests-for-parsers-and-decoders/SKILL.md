---
name: write-fuzz-tests-for-parsers-and-decoders
description: "use this when testing a custom parser, config loader, binary decoder, regex processor or API deserializer against malformed, truncated or adversarial inputs to uncover panics, hangs, OOMs or assertion crashes. Not for testing UI visual layout or business logic acceptance stories."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-22"
  resources: "references/background.md"
  tags: "dev, testing, fuzzing, security, parsers"
  example-task: "Write a cargo-fuzz or Atheris fuzz target for a custom log-line parser to catch unexpected panics, quadratic regex hangs and integer overflows."
---
# Write fuzz tests for parsers and decoders

## When to use / not
- Use for any code parsing untrusted text, JSON/CSV/YAML variants, URLs, network packets, images or binary formats.
- Not for pure pass-through CRUD endpoints with no custom parsing or replacing unit tests of expected happy-path output.

## Steps
1. Pick the right engine for your stack—keeping **coverage-guided fuzzers** (`cargo-fuzz`/libFuzzer for Rust, `go test -fuzz` for Go, Atheris for Python, libFuzzer/AFL++ for C/C++, Jazzer.js for JS/TS) distinct from **property-based testing** libraries (like `fast-check` or Hypothesis)—and enforce explicit CPU, memory and timeout caps on fuzz runs.
2. Keep the harness tiny, deterministic and fast (thousands of execs/sec): convert raw bytes into inputs, invoke the parser directly with NO disk/network/sleep calls, and catch only expected structured parse errors—let panics, out-of-bounds, unhandled exceptions and timeouts fail loudly.
3. Add high-value invariants beyond "does not crash": round-trip checks (parse(encode(x)) == x), differential checks against a simple reference parser, or bounded memory/time limits on adversarial sizes.
4. Seed the corpus with 5–20 tiny valid and near-valid edge samples (empty, single char, nested brackets, max numbers, multi-byte UTF-8) and run a time-boxed fuzz pass (e.g. 5–15 min locally, plus short CI regression run replaying saved crash inputs).
5. Whenever a crash is found, minimize it with the fuzzer minimizer, save the exact tiny input permanently as a normal unit regression test, fix the root cause (checked arithmetic, recursion depth cap, bounded allocations), and rerun the corpus.

## Pitfalls
- Fuzzing an input path that swallows ALL exceptions (except Exception: pass): hides the very bugs you wanted to catch.
- Leaving un-capped recursion or untrusted length headers (allocate Vec::with_capacity(header_len)): causes instant OOM crashes.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
