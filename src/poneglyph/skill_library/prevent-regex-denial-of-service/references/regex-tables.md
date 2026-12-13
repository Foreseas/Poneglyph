# Regex denial-of-service tables

Reference data for the prevent-regex-denial-of-service skill. Local
measurements are from one Linux test box on 2026-10-07 (CPython 3.13.5,
Node 20.19.2, google-re2 1.1.20251105) and show growth, not absolute
speed. Outage and engine facts are from the named primary sources.

## Engines

| Engine | Strategy | Worst case for a fixed pattern | Backrefs / lookaround | Stop a runaway match |
| --- | --- | --- | --- | --- |
| Python `re` | backtracking | exponential | yes | no timeout, holds the GIL; kill a subprocess |
| JavaScript (V8 Irregexp) | backtracking | exponential | yes | no timer fires; terminate a worker |
| V8 `l` flag (`--enable-experimental-regexp-engine`) | automaton | linear | no, rejected at construction | not needed |
| V8 fallback (`--enable-experimental-regexp_engine-on-excessive-backtracks`) | switches after 50,000 backtracks | linear after switch | fallback skipped for backrefs, lookaround, large finite repetition, `u` and `i` flags | partial |
| PCRE / Perl | backtracking | exponential | yes | backtrack or match limits where the host exposes them |
| Java `java.util.regex` | backtracking | exponential | yes | no built-in timeout |
| .NET default | backtracking | exponential | yes | per-regex match timeout, `RegexMatchTimeoutException` |
| .NET `RegexOptions.NonBacktracking` (.NET 7+) | automaton | linear | no | not needed for input; not a boundary for hostile patterns |
| Ruby 3.2+ | backtracking with memoization | linear for about 90 percent of regexes, memory up to about 10x input | yes, but those skip memoization | `Regexp.timeout`, global or per regex |
| RE2, Go `regexp`, Rust `regex` | automaton | linear | no; RE2 also rejects atomic and possessive | not needed |

## Risky shapes and fixes

| Shape | Example | Growth on near-miss | Fix |
| --- | --- | --- | --- |
| Nested overlapping quantifier | `(a+)+$`, `(\w+\s?)+` | exponential | collapse (`a+`), make parts exclusive (`\w+(?:\s\w+)*\s?`), atomic or possessive, or linear engine |
| Outer repetition whose body overlaps the inner one | `^[0-9A-Z]([-.\w]*[0-9A-Z])*$` | exponential | `^[0-9A-Z][-.\w]*(?<=[0-9A-Z])$` |
| Overlapping alternation under a quantifier | `(a\|ab)*c`, `(\w\|\d)+` | exponential | factor branches so they start differently, merge classes |
| Adjacent quantifiers over overlapping sets | `.*.*=.*;`, `\d+\d*x` | polynomial (cubic, quadratic) | one quantifier, or a negated class (`[^=]*=`) |
| Unanchored search ending in a quantifier | `\s+$`, `a+$` with `search` | quadratic | string function (`rstrip`), anchor with `^`, scan from the end, or linear engine |
| Pattern from outside | `new RegExp(userInput)` | unbounded | escape, restricted syntax, or linear engine with size limit |

Lazy quantifiers do not remove ambiguity: Cloudflare counted the same
5,353 steps for `.*.*=.*;` and `.*?.*?=.*?;` on 20 characters.

## Local growth measurements

| Pattern and input | Engine | Result |
| --- | --- | --- |
| `(a+)+$`, n `a` + `!`, n = 18 / 20 / 22 / 24 | Python | 0.022 / 0.084 / 0.33 / 1.26 s |
| `(a+)+$`, n = 27 | Node, main thread | event loop blocked 11.2 s |
| `(a+)+$`, n = 26 / 10,000 | Node `l` flag | 0.2 ms / 2.5 ms |
| `(a+)+$`, n = 40 | Node fallback flag | 1 ms |
| `(a+)+$`, n = 40,000 | RE2 | 0.1 ms |
| `a+$` with search, n = 10,000 / 20,000 / 40,000 | Python | 0.34 / 1.24 / 4.2 s |
| `(?>a+)+$` with search, same n | Python | 0.025 / 0.065 / 0.30 s |
| `[\s\u200c]+$`, n spaces + `x`, n = 5,000 / 10,000 / 20,000 | Python | 0.091 / 0.40 / 1.56 s; `rstrip` 26 microseconds |
| `\s+$`, n = 20,000 / 40,000 | Node | 0.27 / 1.06 s |
| `\s+$`, n = 80,000 | RE2 | under 0.1 ms |
| `.*.*=.*;` on `x=` + n `x`, n = 500 / 1,000 / 2,000 | Python | 0.021 / 0.16 / 1.25 s |
| `.*?.*?=.*?;`, same n | Python | 0.17 / 1.23 / 9.5 s |
| `^[0-9A-Z]([-.\w]*[0-9A-Z])*$` with `re.I`, n = 16 / 18 / 20 / 22 | Python | 0.004 / 0.014 / 0.047 / 0.156 s |
| lookbehind rewrite, n = 10,000 | Python | 0.2 ms, 0 disagreements on 20,000 random strings |
| `(\w+\s?)+` fullmatch, n = 20 / 22 / 24 | Python | 0.056 / 0.24 / 0.92 s |
| `\w+(\s\w+)*` as its rewrite | Python | 1,728 disagreements in 50,000 strings (rejects `ab `) |
| `\w+(?:\s\w+)*\s?`, 30,001 characters | Python | 1.9 ms, 0 disagreements |

Interruption tests: in Python a 10 ms ticker thread ran about 28 times in a
3 s window containing a 2.7 s match (GIL held), while a
`multiprocessing.Process` running `(a+)+$` on 40 characters was
terminated after 0.52 s. In Node `worker.terminate()` stopped a worker
running `(a+)+$` on 60 characters after 305 ms.

## Incidents and studies

| Source | Pattern | Trigger | Impact | Fix |
| --- | --- | --- | --- | --- |
| Stack Overflow postmortem, 2016-07-20 | `^[\s\u200c]+\|[\s\u200c]+$` | post with about 20,000 consecutive spaces not at the end, about 199,990,000 class checks | 34 min outage; home page was the load balancer health check | substring function; health check controls |
| Cloudflare, 2019-07-02 | WAF rule with `.*(?:.*=.*)` | ordinary traffic, rule deployed globally in seconds | 27 min global 502s, CPU near 100 percent on HTTP cores | restore CPU guard, audit 3,868 rules, profile rules in tests, RE2 or Rust regex, staged rule rollout |
| LobeHub PR #16548 | URL path interpolated into `new RegExp` | `(a+)+` path, or `[invalid` | event loop blocked tens of seconds; HTTP 500 | `endsWith` plus prefix check, regression tests |
| Davis et al., ESEC/FSE 2018 | 349,852 npm and 63,352 PyPI unique regexes | | about 1 percent super-linear (3,589 npm, 704 PyPI); 13,018 npm and 705 PyPI modules; CPython CVE-2018-1060, CVE-2018-1061 | developers mostly revised the regex, else trimmed input or replaced it with other logic |
| Ruby 3.2 release notes | `/^a*b?a*$/` on 50,000 `a` + `x` | | 10 s in Ruby 3.1, 0.003 s in 3.2 | memoization plus `Regexp.timeout` |

## Growth-ratio test harness

```python
import time

def worst_ratio(match, prefix, pump, suffix, sizes=(1000, 2000, 4000, 8000)):
    times = []
    for n in sizes:
        s = prefix + pump * n + suffix
        t0 = time.perf_counter()
        match(s)
        times.append(time.perf_counter() - t0)
    return max(b / max(a, 1e-6) for a, b in zip(times, times[1:])), times

# Linear growth doubles time per doubling of n; flag anything clearly worse.
ratio, times = worst_ratio(pattern.search, "", " ", "x")
assert ratio < 2.5 and times[-1] < budget_seconds
```

For exponential candidates use small sizes (10, 12, 14, 16) and a hard
timeout in a subprocess, since one oversized probe can hang the test run.
Pick pumps from the overlapping part of the pattern and a suffix that
forces failure; static tools such as recheck or vuln-regex-detector
report candidate pumps.
