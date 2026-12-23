---
name: fix-ssr-hydration-mismatches
description: "Use this when server-rendered React, Vue, Svelte or Next.js pages log hydration mismatch warnings, flash content, or lose event handlers. Covers non-deterministic render output (dates, random, locale), browser-only APIs during render, invalid HTML nesting, extensions modifying the DOM, and client-only rendering patterns."
metadata:
  version: "1.0.1"
  tags: "hydration, ssr, nextjs, react, hydration-mismatch, server-rendering, nuxt"
  example-task: "Next.js logs 'Text content does not match server-rendered HTML' on pages showing relative times and the user's locale. Fix the mismatches."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Fix ssr hydration mismatches

## Decision table

| Situation | Do |
| --- | --- |
| Time, random, locale formatting | render a stable value on server and client (pass from server), or render after mount |
| window/localStorage in render | read in useEffect and render a placeholder first, or dynamic import with ssr: false |
| Invalid nesting (<div> in <p>, <a> in <a>) | fix HTML; browser parser rewrites it before hydration |
| Unavoidable tiny differences (timestamps) | suppressHydrationWarning on that element only |

## Commands and code

```javascript
function RelativeTime({ iso }) {
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);
  return <time dateTime={iso}>{mounted ? formatRelative(iso) : formatAbsoluteUTC(iso)}</time>;
}
const Map = dynamic(() => import('./Map'), { ssr: false });  // ssr: false works only inside a Client Component
```

## Pitfalls

- Intl formatting differs between Node and browser ICU data and time zones; fix the locale and timeZone explicitly.
- typeof window checks inside render create different trees on server and client; that is the mismatch.
- Browser extensions inject attributes into <html>/<body>; test in a clean profile before chasing them.
- suppressHydrationWarning only works one level deep and should not hide real bugs.
