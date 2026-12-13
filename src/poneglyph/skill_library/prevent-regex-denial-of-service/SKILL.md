---
name: prevent-regex-denial-of-service
description: Keep regular expressions on untrusted input from pinning CPU (ReDoS) by knowing which engines backtrack, spotting ambiguous patterns that are exponential or polynomial on near-miss input (nested or adjacent overlapping quantifiers, overlapping alternation, unanchored search ending in a quantifier), moving to a linear-time engine (RE2, Go, Rust, .NET NonBacktracking, V8 linear mode) where features allow, never compiling user-supplied patterns in a backtracking engine, rewriting unavoidable backtracking patterns and proving equivalence, bounding input and running time with timeouts or killable workers, and catching regressions with growth-ratio tests and staged rollout of rule changes.
metadata:
  version: "1.0.0"
  tags: "regex, regexp, regular-expression, regular-expressions, redos, regex-dos, regex-denial-of-service, denial-of-service, catastrophic-backtracking, backtracking, excessive-backtracking, exponential-regex, polynomial-regex, super-linear-regex, quadratic-regex, slow-regex, regex-hangs, regex-timeout, regex-cpu, cpu-spike, event-loop-blocked, regex-performance, nested-quantifiers, overlapping-quantifiers, ambiguous-regex, star-height, alternation, greedy, lazy-quantifier, atomic-group, possessive-quantifier, lookahead, lookbehind, backreference, re2, google-re2, go-regexp, rust-regex, linear-time-regex, thompson-nfa, nfa, dfa, nonbacktracking, regexoptions-nonbacktracking, match-timeout, regexmatchtimeoutexception, irregexp, v8-linear-flag, experimental-regexp-engine, pcre, python-re, javascript-regex, ruby-regexp-timeout, ruby-3-2-memoization, dotnet-regex, java-regex, trim-regex, whitespace-trim, stack-overflow-outage, cloudflare-outage, waf-rule, user-supplied-regex, regex-injection, new-regexp-user-input, regex-escape, re-escape, input-validation-regex, email-regex, url-regex, anchors, fullmatch, dollar-newline, codeql-redos, recheck, safe-regex, regex-fuzzing, regex-testing"
  requires: "code-reading, test-execution"
  example-task: "Our Node API validates emails and slugs with regexes, trims comments with a whitespace regex, and lets admins configure search filters as regex strings that we pass to new RegExp. A single crafted request froze a pod for 20 seconds last week. Find the dangerous patterns, decide which engine and fixes to use, add limits, and write tests that would have caught it."
  resources: "references/regex-tables.md"
---

# Prevent regex denial of service

Use when code applies a regular expression to input an outsider can
influence (request fields, headers, URLs, uploaded files, log lines,
scraped pages, chat messages), when patterns themselves come from users,
configuration, rule feeds or a WAF, when a service hangs or spikes CPU on
one request, when a security scanner reports ReDoS, or when reviewing
validators, parsers, sanitizers, routers and search features built on
regexes. Inputs are each pattern, where its input and pattern come from,
the maximum input length that can reach it, the language, engine and
version, the features the pattern needs (backreferences, lookaround), and
how the matching thread is scheduled (event loop, worker pool, request
thread). Produce a per-pattern verdict and fix, the engine choice, input
and time limits, and tests.

## Knowledge that changes decisions

The danger depends on the engine, not on regex syntax. Backtracking
engines (Perl, PCRE, Python `re`, JavaScript Irregexp in V8, Java, .NET by
default, Ruby before 3.2) try one way to match, then back up and try the
next, so a pattern with many ways to split the same text can take
exponential or polynomial time on input that almost matches. Automaton
engines (Thompson NFA or DFA: RE2, Go `regexp`, Rust `regex`, .NET
`RegexOptions.NonBacktracking`, V8's experimental linear mode) run in
time linear in the input for a given pattern, but cannot support
backreferences or lookaround. Locally, google-re2 1.1 rejected `(a)\1`,
`a(?=b)`, `(?>a+)` and `a++` at compile time and matched `(a+)+$`
against 40,000 characters in 0.1 ms.

Failures come from ambiguity: one character that two parts of the
pattern can both consume. Exponential shapes are nested quantifiers whose
inner and outer parts overlap (`(a+)+`, `(\w+\s?)+`, .NET's email example
`^[0-9A-Z]([-.\w]*[0-9A-Z])*$`) and quantified alternations whose
branches overlap (`(a|ab)*`, `(\w|\d)+`). Polynomial shapes are adjacent
quantifiers over overlapping sets (`.*.*=`, `\d+\d*`) and, most often
missed, any unanchored search ending in a quantifier that can fail at the
end: the engine retries from every start position. Measured on Python
3.13.5: `(a+)+$` against n `a` plus `!` took 0.022 s at 18 and 1.26 s at
24, about four times per two characters; on Node 20.19.2 the same pattern
at 27 characters blocked the event loop for 11.2 s. Plain `a+$` with
`re.search` took 0.34 s at 10,000 and 4.2 s at 40,000 characters,
quadratic without any nesting.

Both large public outages were this class, and neither was exotic.
Stack Overflow (2016-07-20, 34 minutes) trimmed whitespace with
`^[\s\u200c]+|[\s\u200c]+$`; a post with about 20,000 spaces not at the
end cost roughly 200 million character checks per page view, the home
page was the load balancer health check, so every server was pulled; the
fix was a substring function. Locally `[\s\u200c]+$` took 1.56 s on
20,000 spaces plus `x`, `str.rstrip` 26 microseconds. Cloudflare
(2019-07-02, 27 minutes, global 502s) shipped a WAF rule whose core was
`.*(?:.*=.*)` to every machine at once through a deploy path built for
speed; the Lua WAF used PCRE without a backtracking guard because that
guard had been removed in a refactor weeks earlier, and the test suite
did not measure CPU. Their fixes were the guard, an audit of all 3,868
rules, performance profiling in tests, moving to RE2 or Rust regex, and
staged rollout of rules.

Lazy quantifiers do not fix ambiguity. Cloudflare reported that
`.*?.*?=.*?;` takes exactly as many steps as `.*.*=.*;`. Locally on
Python the lazy version was worse: about 1.2 s against 0.16 s at 1,000
characters, both roughly cubic.

Input length limits reduce polynomial cases and do not save exponential
ones. 24 characters already cost over a second above, so an audit rule
such as "input under 100 characters is likely safe" (seen in a published
ReDoS-hunting agent skill) is wrong for exponential patterns. Compute the
worst case at the real maximum length instead.

Patterns from outsiders are code. .NET's guidance states the engine
assumes trusted patterns and that timeouts and NonBacktracking are not a
security boundary against hostile patterns. LobeHub's skill importer
(PR #16548) interpolated a URL path into `new RegExp`, so `(a+)+` blocked
the server for tens of seconds and `[invalid` produced HTTP 500; the fix
was plain `endsWith` and prefix checks. Escape literals (`re.escape`,
`Regex.Escape`, an escaping helper in JavaScript), translate a restricted
syntax such as wildcards yourself, or run user patterns only in a linear
engine with a pattern-size limit.

Runtimes differ in whether a runaway match can be stopped. Python `re` has
no timeout and holds the GIL during a match: a ticker thread scheduled
every 10 ms ran about 28 times in a 3 s window that included a 2.7 s
match; only a separate process could be killed (0.52 s with
`multiprocessing`). In Node no timer fires while a regex runs, but
`worker.terminate()` stopped a running catastrophic match in a worker
after 305 ms. .NET has a per-regex match timeout that throws
`RegexMatchTimeoutException`. Ruby 3.2 added memoization that makes about
90 percent of regexes linear (memory up to about ten times the input) and
`Regexp.timeout`, global or per regex; memoization does not apply to
backreferences, lookaround or huge fixed repetitions. V8's linear engine
needs `--enable-experimental-regexp-engine` for the `l` flag, which
rejects unsupported patterns at construction ("Cannot be executed in
linear time"); the fallback flag switches after 50,000 backtracks but not
for backreferences, lookaround, large finite repetition or the `u` and
`i` flags.

Prevalence and tooling: Davis et al. (ESEC/FSE 2018) found about 1 percent
of unique regexes super-linear in npm (3,589) and PyPI (704), in 13,018
npm modules and 705 PyPI modules, including core libraries (CVE-2018-1060
and CVE-2018-1061 in CPython). Anti-pattern heuristics had few false
negatives and many false positives, so a shape match is a reason to
measure, not a verdict. Atomic groups and possessive quantifiers exist in
Python since 3.11 (verified on 3.13.5, contrary to a published regex agent
skill that says Python lacks them), PCRE, Java and .NET (atomic groups
only), but not in JavaScript; they remove
backtracking inside the group, not the retry-per-start-position cost
(`(?>a+)+$` still took 0.30 s at 40,000 characters in Python).

Correctness bugs ride along. In Python `^\d+$` accepts `123\n` because `$`
matches before a final newline; use `fullmatch` or `\Z`. Python `\d`
matches non-ASCII digits such as Arabic-Indic unless `re.ASCII` is set.
JavaScript `$` without the `m` flag does not match before a newline.

## Method

1. Inventory every regex on a path an outsider can reach, including
   patterns built at runtime, config and rule files, routing tables,
   validation libraries and template engines. Record input source, max
   length that can actually arrive (after body limits, decompression and
   concatenation), engine and version, flags, and which thread runs it.
2. Remove regexes that are not needed: trimming, prefix and suffix
   checks, splitting on a literal, and parsing JSON, HTML, CSV, URLs or
   emails belong to string functions or real parsers.
3. For each remaining pattern decide the engine. If it needs no
   backreferences or lookaround, use a linear engine (RE2 bindings,
   Go, Rust, .NET NonBacktracking) and stop worrying about shape. Check
   capture semantics and Unicode classes after the switch with the
   differential test from step 6.
4. Treat user-supplied patterns as untrusted code: prefer escaping or a
   restricted syntax; if real regex is a product feature, compile only in
   a linear engine with limits on pattern length and compiled size, and
   catch compile errors as 400, never 500.
5. Where backtracking must stay, rewrite for unambiguity so each
   character has one way to be consumed: make adjacent and nested parts
   mutually exclusive (`(\w+\s?)+` becomes `\w+(?:\s\w+)*\s?`), replace an
   outer repetition by a lookbehind or lookahead check (.NET's
   `^[0-9A-Z][-.\w]*(?<=[0-9A-Z])$`), anchor or reverse-scan trailing
   quantifiers, factor alternations so branches start differently, and use
   atomic or possessive forms where the flavor has them.
6. Prove a rewrite is equivalent with a differential test: original and
   rewrite against many random and edge strings from the pattern's
   alphabet, plus the existing positive and negative examples. In local
   runs, 20,000 random strings over `aZ9-._!` gave no disagreement for the
   .NET rewrite, while the rewrite `\w+(\s\w+)*` for `(\w+\s?)+` that a
   published regex agent skill recommends disagreed on 1,728 of 50,000
   strings (it rejects a trailing space such as `ab `); adding `\s?` fixed
   it, with 0 disagreements and 2 ms on 30,001 characters.
7. Bound the work: cap input length before matching, set a per-match
   timeout where the engine has one (.NET, Ruby 3.2+), otherwise run
   matching on untrusted input in a killable worker or subprocess with a
   deadline, and fail closed with a clear error. A timeout is a seat belt,
   not a fix: log the pattern id and input size when it fires.
8. Add growth-ratio tests: for each pattern build near-miss inputs
   prefix + pump repeated n times + failing suffix, run at doubling n up to
   the real maximum, and fail when time grows faster than about linear
   (ratio above about 2.5 per doubling) or exceeds the latency budget at
   max length. Use static analyzers (CodeQL's ReDoS queries, recheck,
   vuln-regex-detector) to find candidates and pumps, then measure.
9. Ship pattern changes like code: CPU-profiled tests in CI, staged
   rollout for rule feeds with a fast kill switch, and alerts on regex
   timeout counts and per-request CPU.
10. Fix the correctness bugs found on the way: full-string anchoring with
    `fullmatch` or `\Z`, ASCII flags where the format is ASCII, and
    explicit flags instead of global defaults.

Read [regex tables](references/regex-tables.md) for engine capabilities,
risky shapes with rewrites, measured growth on Python, Node and RE2, and a
growth-ratio test harness.

## Boundaries and failure modes

Typical failures: judging a pattern safe because it passes valid examples,
when near-misses are the attack; trusting shape heuristics without
timing, or dismissing a measured blow-up because the shape looks benign;
assuming short input is safe for exponential patterns; switching greedy
to lazy and calling it fixed; adding atomic groups and missing the
quadratic retry of unanchored search; compiling `new RegExp(userInput)` or
config-supplied patterns in a backtracking engine; thread-based timeouts
in Python, or `setTimeout` guards in Node, that cannot interrupt a match;
a timeout that is caught and retried, multiplying the cost; health checks
that run expensive regexes, turning one bad record into a full outage;
global rule pushes without CPU tests or staged rollout; moving to RE2 and
silently changing match semantics; and validation regexes that are not
anchored to the whole string.

Rate limiting and concurrency caps for expensive endpoints belong to the
rate limits skill; finding which code burns CPU in production to the
performance profiling skill; staged delivery of rule and config changes to
the progressive rollout skill; Unicode classes, normalization and
confusables to the text and Unicode skill; generators for adversarial
strings to the property-based testing skill; webhook and URL parsing to
the webhook skill. Full parsers, grammar design and general input
validation architecture are out of scope.

Completion means every reachable regex is listed with its engine, input
bound and verdict; regexes without backtracking-only features run in a
linear engine or have a measured linear worst case; no outsider-supplied
pattern reaches a backtracking engine; rewrites have passing differential
tests; matches on untrusted input are bounded in length and time with a
working interruption mechanism; growth-ratio tests run in CI; and pattern
or rule changes ship staged with CPU monitoring.
