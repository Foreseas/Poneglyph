---
name: search-code-fast-with-ripgrep-and-fd
description: "use this when you need to find files and text in large codebases quickly with ripgrep (rg) and fd: regex and fixed-string search, file-type filters, ignore rules, hidden files, context and safe bulk replacements. Not for semantic code navigation or refactoring tools."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "ripgrep, fd, cli-search, codebase, developer-tools"
  example-task: "Find all calls to a deprecated function across a monorepo, excluding vendored code, and rename them safely."
---
# Search code fast with ripgrep and fd

## When to use / not
- Use for text search in repositories.
- Not for language-aware rename (use the IDE/LSP).

## Steps
1. Search with type filter: rg -n 'old_func\(' -t py; list types with rg --type-list.
2. Literal text with special characters: rg -F 'config.get("a.b")'.
3. Exclude paths: rg 'x' -g '!vendor/**'; include ignored and hidden files with -uu when gitignore hides them.
4. Show context -C 2; only file names -l; counts --count.
5. Find files by name: fd -e yaml compose; fd -H for hidden.
6. Bulk replace safely: preview the actual substitution first (`rg -n 'old' -r 'new'`), then pass NUL-delimited paths guarding empty input and option-like filenames (`rg -l0 'old' | xargs -0r -- sed -i 's/old/new/g'`), and review `git diff`.

## Pitfalls
- Missing results because .gitignore excludes them: rg respects ignore files by default.
- Regex metacharacters like ( . in patterns: use -F or escape.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
