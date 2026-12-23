---
name: manage-go-modules-and-versions
description: "Use this when working with Go modules: adding and upgrading dependencies, major version suffixes (/v2), replace directives, private modules (GOPRIVATE), go and toolchain directives, vendoring, workspaces, and retracting bad releases."
metadata:
  version: "1.0.1"
  tags: "go-modules, go-mod, semantic-import-versioning, goprivate, replace-directive, golang, dependencies"
  example-task: "We need to release v2 of our Go library with breaking changes, use a private GitHub module in CI, and pin the Go toolchain. How?"
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 16/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Manage go modules and versions

## Decision table

| Situation | Do |
| --- | --- |
| Breaking release v2+ | module path ends in /v2 in go.mod and imports; tag v2.0.0 |
| Private repos | GOPRIVATE=github.com/acme/* plus git credentials (netrc or url.insteadOf) |
| Local development across modules | go work (workspaces) instead of committed replace directives |
| Bad published version | retract directive in go.mod and publish a new version |

## Commands and code

```bash
go mod edit -module github.com/acme/lib/v2   # then update imports
go get github.com/acme/dep@v1.8.2 && go mod tidy
go env -w GOPRIVATE=github.com/acme/*
git config --global url."https://x-access-token:${TOKEN}@github.com/".insteadOf "https://github.com/"  # CI only: writes the token in plain text; prefer a credential helper
go work init ./app ./lib
# go.mod: go 1.23  toolchain go1.23.4   retract v1.4.0 // broken build
```

## Pitfalls

- Tagging v2.0.0 without changing the module path makes Go treat it as incompatible (+incompatible) or ignore it.
- replace directives in a library's go.mod are ignored by its consumers.
- go mod tidy can raise the go directive when dependencies need it.
- The checksum database pins the first content seen for a version, so a moved tag fails verification; publish fixes as a new version (retract the bad one).
