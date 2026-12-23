---
name: write-table-driven-subtests-and-benchmarks-in-golang
description: "use this when structuring idiomatic Go unit tests with `t.Run` table slices and allocation-aware `testing.B` microbenchmarks verified with `benchstat`. Not for browser end-to-end UI testing."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "testing, golang, benchmarks, unit-tests, performance"
  example-task: "Write table-driven subtests with `t.Parallel()` and a `BenchmarkParse` suite compared via `benchstat`."
---
# Write table-driven subtests and benchmarks in Golang

## When to use / not
- You are testing Go functions across many edge cases or comparing CPU/allocation performance of two Go implementations.
- You are load-testing distributed HTTP services across a network (use k6 or vegeta instead).

## Steps
1. Define a slice (or map) of named test-case structs (`name`, inputs, `want`, `wantErr`) and execute each case inside `t.Run(tc.name, func(t *testing.T) { ... })` so failures print the exact failing case name and individual cases can be filtered via `go test -run TestFoo/edge_case`.
2. Mark shared assertion helpers with `t.Helper()` so failure line numbers point to the test case rather than the helper, and use `t.TempDir()` / `t.Setenv()` for automatic isolated cleanup.
3. Run `go test -race -count=1 ./...` to catch data races and bypass cached passing test results when validating concurrency or flaky paths.
4. For benchmarks (`func BenchmarkX(b *testing.B)`), perform setup before `b.ResetTimer()`, call `b.ReportAllocs()`, run the code inside `for b.Loop()` (Go 1.24+) or `for i := 0; i < b.N; i++`, and assign results to a package-level sink or `b.Loop()` to prevent compiler dead-code elimination.
5. Capture at least 6–10 samples (`go test -bench=BenchmarkX -benchmem -count=10 ./... > old.txt`) before and after optimization, then compare statistically using `benchstat old.txt new.txt`.

## Pitfalls
- Calling `t.Parallel()` inside a subtest loop when `go.mod` sets Go <1.22 (or when loop variables are not declared with `:=`) without shadowing `tc := tc`, causing subtests to share the final loop element.
- Comparing single-run (`-count=1`) benchmark outputs and celebrating 3% noise as a real speedup without `benchstat` p-values.
- Using `t.Setenv()` in a test that calls `t.Parallel()` OR whose parent test calls `t.Parallel()`, which panics because environment variables are process-global.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
