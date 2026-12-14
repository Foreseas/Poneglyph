# Background: crawling and indexing

## Notes
The Robots Exclusion Protocol was standardised as RFC 9309 in 2022. It controls crawling, not indexing: search engines may index a URL they were not allowed to crawl if other pages link to it, showing it without a description. The noindex rule (meta robots or X-Robots-Tag) controls indexing but only works if the crawler can fetch the URL. Google documents that it ignores crawl-delay and the sitemap priority and changefreq fields and only trusts lastmod when it is accurate. Canonical annotations, redirects and sitemap inclusion are signals that Google combines to choose a canonical URL.

## Result format
A table of URL patterns with the chosen control (robots rule, noindex, canonical, redirect, auth), the exact robots.txt and header snippets, and checks in Search Console (URL Inspection, Page indexing report).

## Failure cases
- noindex added but page still indexed: check that robots.txt does not block it and request recrawl via URL Inspection.
- JavaScript-inserted noindex or canonical: Google may skip rendering when the raw HTML has noindex, and may index before rendering; put the directives in the server HTML.
- Parameter duplicates: canonical to the clean URL and avoid linking to parameter versions internally.

## Sources (checked 2026-12-14)
- RFC 9309, Robots Exclusion Protocol (2022).
- Google Search Central documentation: robots.txt introduction and specification, block indexing with noindex, robots meta tag and X-Robots-Tag, build and submit a sitemap, consolidate duplicate URLs, localized versions (hreflang), Removals tool.
- sitemaps.org protocol.
