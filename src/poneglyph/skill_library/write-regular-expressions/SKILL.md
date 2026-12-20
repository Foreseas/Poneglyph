---
name: write-regular-expressions
description: "use this when you write, read or debug a regular expression to find, validate, extract or replace text in code, editors or command-line tools: choosing the right regex flavour, anchors, character classes, groups, quantifiers and greediness, escaping, testing with examples and edge cases, and avoiding catastrophic backtracking. Not for parser design or security review of regex denial of service alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "programming, regex, regular-expressions, text-processing, pattern-matching, debugging"
  example-task: "Write a regex that extracts ISO dates (YYYY-MM-DD) from log lines."
---
# Write regular expressions

## Steps
1. **Know the flavour**: PCRE, JavaScript, Python `re`, RE2 (Go), POSIX. Features differ (lookbehind, named groups, Unicode).
2. **Define what should and should not match**; write example strings for both.
3. **Build piece by piece**:
   - literals and escapes (`.` `\` `\$` …);
   - character classes `[a-z]`, `\d`, `\w`, `\s`;
   - anchors `^`, `$`, `\b`;
   - quantifiers `?` `*` `+` `{m,n}`;
   - groups `( )`, non-capturing `(?: )`, named `(?P<name> )` / `(?<name> )`;
   - alternation `|`.
4. **Greedy vs lazy**: `.*` is greedy; `.*?` lazy.
5. **Test** with positive and negative examples, edge cases (empty, unicode, whitespace).
6. **Readability**: use verbose mode (`x` flag) and comments for complex patterns; prefer simpler patterns.
7. **Performance**: avoid nested quantifiers like `(a+)+` that cause catastrophic backtracking (see prevent-regex-denial-of-service).
8. **Replace**: replacement syntax depends on the engine (e.g. `$1` and `$$` for literal `$` in JavaScript/PCRE/VS Code; `\1` or `\g<1>` in Python `re.sub`).

## Pitfalls
- Using regex for HTML/JSON parsing.
- Forgetting to escape user input (`re.escape`).
- Assuming `\d` matches only ASCII digits (Unicode in some engines).

Background, result format, failure cases and sources: [references/background.md](references/background.md).
