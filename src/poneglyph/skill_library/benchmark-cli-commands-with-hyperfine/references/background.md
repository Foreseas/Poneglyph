# Benchmark CLI commands with hyperfine: background

## Notes
hyperfine reports a relative speedup with uncertainty, and warns on statistical outliers.

## Result format
Markdown table of commands, mean, σ, relative speed, environment notes.

## Failure cases
- Outlier warning: close background apps or increase warmup.
- Very short commands (<5 ms): use -N to avoid shell overhead.

## Sources (checked 2026-12-21)
- hyperfine documentation (github.com/sharkdp/hyperfine)
- Brendan Gregg, Systems Performance, benchmarking chapter (brendangregg.com)
