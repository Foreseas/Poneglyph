# Write table-driven subtests and benchmarks in Golang: background

## Notes
Go 1.24 introduced `b.Loop()`, which automatically handles timer start/stop and prevents the compiler from optimizing away the benchmarked call.

## Result format
Table-driven `_test.go` passing `go test -race -count=1 ./...`, plus `benchstat` comparison table showing ns/op, B/op, allocs/op, and statistical significance.

## Failure cases
- Benchmark shows suspiciously tiny 0.2 ns/op—compiler eliminated the call because its return value was unused; assign to a package-level variable or use `b.Loop()`.
- High variance (>10% spread/±) or `~` in `benchstat`—note `~` specifically means no statistically significant difference was detected (read the `±` spread separately for noise); close heavy background apps, increase `-count=10` or `-benchtime=2s`, and pin the CPU governor on Linux.
- Diffs on complex structs are unreadable with `!=`—use `google/go-cmp` (`cmp.Diff(want, got)`) to print clean field-level diffs.

## Sources (checked 2026-12-23)
- Go Standard Library `testing` Package Documentation: https://pkg.go.dev/testing
- Go Wiki TableDrivenTests Idioms: https://go.dev/wiki/TableDrivenTests
- Go Perf `benchstat` Statistical Benchmark Comparison Tool: https://pkg.go.dev/golang.org/x/perf/cmd/benchstat
