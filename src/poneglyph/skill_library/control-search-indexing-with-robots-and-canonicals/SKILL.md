---
name: control-search-indexing-with-robots-and-canonicals
description: "use this when deciding how search engines crawl and index a website: robots.txt versus noindex (blocking crawling does not remove pages from results), X-Robots-Tag for PDFs and files, removing pages quickly, sitemap limits and which fields search engines ignore, rel=canonical for duplicates and parameters, hreflang for language versions, protecting staging sites, and redirects or 404/410 for moved and deleted pages. Not for writing page copy (write-landing-page-copy) or speed work (optimize-largest-contentful-paint)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "seo, technical-seo, robots-txt, noindex, x-robots-tag, sitemap, canonical, hreflang, crawling, indexing, search-console"
  example-task: "Our staging site and old PDF price lists show up in Google even though robots.txt disallows them; fix indexing for staging, PDFs and the URL parameters of the shop."
---

# Control search indexing with robots and canonicals

## When to use / not

Use for technical indexing decisions. Not for copywriting or page speed.

## Pick the right control

| Goal | Use | Do not |
| --- | --- | --- |
| Keep a page out of results | `<meta name="robots" content="noindex">` or header `X-Robots-Tag: noindex` (for PDFs and other files) | block it in robots.txt at the same time: the crawler must fetch the page to see noindex |
| Save crawl effort on endless URLs (filters, internal search) | robots.txt `Disallow` | expect it to deindex: blocked URLs can still appear (without snippet) when linked |
| Staging or private sites | HTTP authentication or IP allowlist | rely on robots.txt or noindex alone |
| Remove fast (urgent) | Search Console Removals (temporary, about 6 months) plus noindex or 404/410 for the permanent fix | use removals as the only fix |
| Moved page | 301 or 308 redirect to the new URL | redirect everything to the home page (treated as soft 404) |
| Deleted page | 404 or 410 | 200 with "not found" text |

## robots.txt facts (RFC 9309)

- One file per host, protocol and port at `/robots.txt`; rules are case-sensitive path prefixes, `*` and `$` wildcards are supported by major engines.
- The most specific (longest) matching rule wins; Google prefers Allow on a tie. Google ignores `crawl-delay`. Parsers may stop at 500 KiB.
- A 5xx on robots.txt can pause crawling of the whole site; a 404 means "everything allowed".

## Canonicals

- `<link rel="canonical" href="https://example.com/product/x">` with an absolute URL, also self-referencing on canonical pages; for files use the HTTP `Link` header.
- It is a hint: internal links, sitemaps and redirects should agree with it.
- Paginated pages canonicalise to themselves, not to page 1. Do not combine noindex with a canonical pointing elsewhere.

## Sitemaps

- At most 50,000 URLs and 50 MB uncompressed per file; use a sitemap index above that. List only canonical, indexable 200 URLs.
- Google ignores `priority` and `changefreq`; `lastmod` is used only if it is consistently accurate.
- Reference it in robots.txt (`Sitemap: https://...`) and submit it in Search Console.

## hreflang

Every language version lists all versions including itself, links must be reciprocal, codes are ISO 639-1 language plus optional ISO 3166-1 region (`en-GB`, not `en-UK`), add `x-default` for the selector or fallback page.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
