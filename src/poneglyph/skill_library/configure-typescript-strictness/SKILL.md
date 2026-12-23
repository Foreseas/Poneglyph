---
name: configure-typescript-strictness
description: "Use this when setting up or tightening tsconfig for a TypeScript project. Covers strict family flags, noUncheckedIndexedAccess, exactOptionalPropertyTypes, module/moduleResolution choices (NodeNext, Bundler), isolatedModules, skipLibCheck trade-offs, project references, and incremental adoption."
metadata:
  version: "1.0.1"
  tags: "typescript, tsconfig, strict-mode, nouncheckedindexedaccess, moduleresolution, type-safety, nodejs"
  example-task: "Our TypeScript backend has strict off and crashes on undefined array lookups and env vars. Tighten the config incrementally."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Configure typescript strictness

## Decision table

| Situation | Do |
| --- | --- |
| Baseline | strict: true (includes strictNullChecks, noImplicitAny, strictFunctionTypes...) |
| Index access returning undefined | noUncheckedIndexedAccess: true |
| Node ESM packages | module and moduleResolution NodeNext |
| Bundled frontends | moduleResolution bundler with module esnext or preserve |
| Transpile with esbuild/swc/Vite | isolatedModules: true (and verbatimModuleSyntax) |

## Commands and code

```json
{
  "compilerOptions": {
    "target": "ES2022", "module": "NodeNext", "moduleResolution": "NodeNext",
    "strict": true, "noUncheckedIndexedAccess": true, "noImplicitOverride": true,
    "isolatedModules": true, "verbatimModuleSyntax": true, "skipLibCheck": true
  }
}
```

## Pitfalls

- Turning on strict in a big codebase: enable it, add // @ts-expect-error at existing errors via a script, then burn them down.
- Type assertions (as Foo) and non-null assertions (!) bypass checks; lint them (no-non-null-assertion).
- Environment variables are string | undefined; validate them at startup with a schema.
- With NodeNext, relative imports in ESM need explicit .js extensions.
