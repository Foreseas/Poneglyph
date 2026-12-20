---
name: add-structured-data-markup
description: "use this when you add or fix schema.org structured data (JSON-LD) on web pages for search engines: choosing supported types like Product, Article, Organization, LocalBusiness, Event, Recipe or BreadcrumbList, required properties, matching visible content and validating. Not for general on-page SEO or LLM structured output."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "web, structured-data, schema-org, json-ld, rich-results, seo"
  example-task: "Add Product structured data with price and reviews to an online shop product page."
---
# Add structured data markup

## When to use / not
- Use for machine-readable page markup that can enable rich results.
- Not for content SEO (see audit-on-page-seo), indexing control (control-search-indexing-with-robots-and-canonicals) or JSON from LLMs (get-structured-output-from-llms).

## Steps
1. **Pick the type** that matches the page's main content and that the search engine documents (Google's search gallery lists supported features and required properties).
2. **Use JSON-LD** in a `<script type="application/ld+json">` block in the page head or body.
   ```html
   <script type="application/ld+json">
   {"@context":"https://schema.org","@type":"Product","name":"Steel bottle 0.75 l",
    "image":["https://example.com/b.jpg"],
    "offers":{"@type":"Offer","price":"24.90","priceCurrency":"EUR",
              "availability":"https://schema.org/InStock"}}
   </script>
   ```
3. **Fill required and recommended properties**; use absolute URLs, ISO 8601 dates, ISO 4217 currency codes.
4. **Match visible content**: prices, ratings and dates in markup must appear on the page.
5. **Nest related entities** (Offer in Product, Organization as publisher) and use `@id` to connect them across pages.
6. **Validate**: Google Rich Results Test for eligibility, Schema Markup Validator for syntax; then watch Search Console enhancement reports.
7. **Generate server-side** from the same data as the page so values never drift.

## Pitfalls
- Markup is a hint, not a guarantee of rich results.
- Google dropped HowTo rich results in 2023 and retired FAQ rich results in May 2026; always verify current support in Google's search gallery.
- Marking up hidden or misleading content can cause a manual action.
- Self-serving review markup for your own business (LocalBusiness/Organization) is not shown.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
