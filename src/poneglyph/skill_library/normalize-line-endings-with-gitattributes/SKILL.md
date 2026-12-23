---
name: normalize-line-endings-with-gitattributes
description: "Use this when a repository has CRLF/LF churn, whole-file diffs, broken shell scripts on Linux (\\r: command not found), or binary files corrupted by conversion. Covers .gitattributes text=auto and eol settings, core.autocrlf per OS, renormalizing existing files, and marking binary types."
metadata:
  version: "1.0.0"
  tags: "line-endings, gitattributes, crlf, autocrlf, renormalize, git, cross-platform"
  example-task: "Windows developers commit CRLF files, our Linux CI fails with '/bin/bash^M: bad interpreter', and diffs show every line changed. Fix line endings for good."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Normalize line endings with gitattributes

## Decision table

| Situation | Do |
| --- | --- |
| Repo-wide policy | .gitattributes with * text=auto eol=lf (overrides personal autocrlf) |
| Windows-only files (bat, cmd, sln) | *.bat text eol=crlf |
| Binaries | *.png binary (no conversion, no text diff) |
| Existing mixed files | git add --renormalize . in one dedicated commit |

## Commands and code

```text
# .gitattributes
* text=auto eol=lf
*.sh text eol=lf
*.bat text eol=crlf
*.cmd text eol=crlf
*.png binary
*.jpg binary
# then: git add --renormalize . && git commit -m 'Normalize line endings'
```

## Pitfalls

- core.autocrlf is per-machine and inconsistent across a team; .gitattributes is versioned and wins.
- Editors may still save CRLF; add an .editorconfig with end_of_line = lf.
- Renormalization touches many files; merge it when few branches are open.
- Files detected as binary by heuristics can be wrong; declare types explicitly.
