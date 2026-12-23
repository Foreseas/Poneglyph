---
name: replace-text-across-codebases-safely
description: "Use this when doing search-and-replace or renames across many files from the command line. Covers ripgrep for finding, sed -i portability between GNU and BSD/macOS, regex escaping, excluding vendored and binary files, previewing diffs, handling filenames with spaces, and using language-aware refactoring when available."
metadata:
  version: "1.0.1"
  tags: "search-replace, sed, ripgrep, refactoring, regex, cli, codemod"
  example-task: "Rename the function getUserData to fetchUserProfile across a 3000-file repo on macOS and Linux CI without touching node_modules or binary files."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Replace text across codebases safely

## Decision table

| Situation | Do |
| --- | --- |
| Find occurrences | rg -l 'pattern' (respects .gitignore, skips binaries) |
| Replace in tracked files | git ls-files -z \| xargs -0 sed (or perl -pi) on the matched list |
| Identifiers in typed languages | IDE/LSP rename or codemods (jscodeshift, ast-grep, comby) to avoid partial matches |
| Always | review git diff, run tests, commit separately |

## Commands and code

```bash
rg -l -w 'getUserData' -0 | xargs -0 perl -pi -e 's/\bgetUserData\b/fetchUserProfile/g' --
# GNU sed: sed -i 's/old/new/g' f   BSD/macOS sed: sed -i '' 's/old/new/g' f
# portable: perl -pi -e works the same on both
git diff --stat && git diff | head -50
ast-grep run -p 'getUserData($$$A)' -r 'fetchUserProfile($$$A)' -l ts -U
```

## Pitfalls

- sed -i behaves differently on macOS (requires a suffix argument); scripts break across platforms.
- Without word boundaries, getUserDataCache becomes fetchUserProfileCache.
- Filenames with spaces break xargs without -0/-print0.
- Replacing in generated or lock files corrupts them; exclude and regenerate instead.
