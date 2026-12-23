---
name: publish-npm-packages-correctly
description: "Use this when publishing a JavaScript/TypeScript library to npm. Covers the files field and npm pack inspection, exports and types, peerDependencies vs dependencies, provenance with trusted publishing, prepublish build steps, semver and dist-tags, and avoiding leaking secrets in tarballs."
metadata:
  version: "1.0.1"
  tags: "npm-publish, package-json, exports, peer-dependencies, provenance, typescript-library, nodejs"
  example-task: "Publish our internal TypeScript utility as a public npm package: correct ESM/CJS entry points and types, no source maps of private code or .env files, with provenance."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Publish npm packages correctly

## Decision table

| Situation | Do |
| --- | --- |
| Limit tarball contents | files: ["dist"] and check with npm pack --dry-run |
| Frameworks the host app provides (react) | peerDependencies, not dependencies |
| Types | types condition first in each exports entry; validate with are-the-types-wrong (attw) |
| Publish from CI | npm trusted publishing (OIDC) / npm publish --provenance |

## Commands and code

```bash
npm pack --dry-run                 # inspect files that would be published
npx @arethetypeswrong/cli --pack .
npx publint
npm publish --provenance --access public
npm dist-tag add acme-lib@2.0.0-rc.1 next
```

## Pitfalls

- Without files or .npmignore, everything not gitignored ships, including .env files that are gitignored differently in subfolders.
- Unpublishing is simple only within 72 hours (and without dependents); later it needs no dependents, under 300 downloads last week and a single owner. A version number is never reusable; deprecate instead.
- Putting react in dependencies installs a second copy and breaks hooks.
- Missing "types" for the require condition breaks CommonJS TypeScript consumers.
