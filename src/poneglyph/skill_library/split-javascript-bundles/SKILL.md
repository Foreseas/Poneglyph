---
name: split-javascript-bundles
description: "Use this when a web app ships large JavaScript bundles and loads slowly. Covers analyzing bundles, route-based code splitting with dynamic import, lazy components, vendor chunking trade-offs, tree-shaking blockers (CommonJS, side effects), duplicate dependencies, and preloading chunks."
metadata:
  version: "1.0.0"
  tags: "code-splitting, bundle-size, dynamic-import, tree-shaking, webpack, vite, web-performance"
  example-task: "Our React SPA's main bundle is 2.8 MB; the chart library and admin pages load for every visitor. Split the bundle."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Split javascript bundles

## Decision table

| Situation | Do |
| --- | --- |
| Find what is big | bundle analyzer (rollup-plugin-visualizer, webpack-bundle-analyzer, source-map-explorer) |
| Rarely visited routes or heavy widgets | dynamic import / React.lazy with Suspense |
| Library not tree-shaken | ESM build, sideEffects: false in package.json, named imports (lodash-es) |
| Duplicate versions | npm ls <pkg>, dedupe or overrides |

## Commands and code

```javascript
const Charts = React.lazy(() => import('./Charts'));
<Suspense fallback={<Spinner />}><Charts data={d} /></Suspense>
// Vite analysis: npx vite-bundle-visualizer
// npx source-map-explorer dist/assets/*.js
import debounce from 'lodash-es/debounce';  // not import _ from 'lodash'
```

## Pitfalls

- Splitting too finely creates request waterfalls; prefetch likely next routes.
- A single shared vendor chunk changes whenever any dependency changes and busts caches; split stable large libraries separately.
- Moment.js locales and similar dynamic requires bundle everything unless excluded.
- Measure with production builds; dev builds are not representative.
