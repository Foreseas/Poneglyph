---
name: resolve-esm-and-commonjs-interop
description: "Use this when Node.js projects hit ERR_REQUIRE_ESM, 'Cannot use import statement outside a module', missing default exports, or dual-package hazards. Covers type: module, file extensions, require(esm) in Node 22+, dynamic import from CJS, package.json exports conditions, TypeScript output settings, and Jest/ts-node configuration."
metadata:
  version: "1.0.1"
  tags: "esm, commonjs, nodejs, package-exports, require-esm, typescript, modules"
  example-task: "After upgrading a dependency to ESM-only our CommonJS TypeScript service fails with ERR_REQUIRE_ESM. Fix it with minimal churn."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Resolve esm and commonjs interop

## Decision table

| Situation | Do |
| --- | --- |
| CJS app needs an ESM-only package | Node 22.12+/20.19+ supports require(esm) for sync ESM; otherwise await import() or migrate to ESM |
| Migrating app to ESM | "type": "module", .js extensions in relative imports, TS module NodeNext |
| Publishing a library | exports map with import/require conditions and types; test both |
| Tooling (Jest) in ESM | Vitest, or Jest with experimental VM modules |

## Commands and code

```json
{
  "name": "acme-lib",
  "type": "module",
  "exports": {
    ".": { "import": { "types": "./dist/index.d.ts", "default": "./dist/index.js" },
           "require": { "types": "./dist/index.d.cts", "default": "./dist/index.cjs" } }
  }
}
// CJS consumer (no top-level await): import('esm-only-pkg').then(({ x }) => { ... });
```

## Pitfalls

- __dirname and require do not exist in ESM; use import.meta.dirname (Node 20.11+) or fileURLToPath(import.meta.url).
- Shipping both ESM and CJS copies can load two instances of the same module (dual package hazard), breaking instanceof and singletons.
- The exports field blocks deep imports not listed in it.
- Default import of a CJS module in ESM gives module.exports; named imports work only when statically detectable.
