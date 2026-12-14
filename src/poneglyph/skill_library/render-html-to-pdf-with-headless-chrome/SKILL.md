---
name: render-html-to-pdf-with-headless-chrome
description: "use this when generating PDFs such as invoices, reports or tickets from HTML with headless Chrome or Chromium through Puppeteer, Playwright or the DevTools printToPDF command: print media and @page size and margins, page breaks and repeating table headers, backgrounds and colours, header and footer templates with page numbers, waiting for fonts and data, fonts in containers, sandboxing untrusted HTML, and throughput. Not for PDF/UA accessibility validation (generate-accessible-pdf-documents) or print-shop files with bleed and CMYK (prepare-print-ready-pdfs)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-14: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "pdf-generation, html-to-pdf, headless-chrome, chromium, puppeteer, playwright, print-css, page-breaks, invoice-pdf, reporting"
  example-task: "Our Puppeteer invoice PDFs lose the coloured header bar, split table rows across pages and show the wrong font in Docker; fix the rendering setup."
---

# Render HTML to PDF with headless Chrome

## When to use / not

Use for Chromium-based HTML-to-PDF. Siblings: tagged, validated accessible PDFs -> generate-accessible-pdf-documents; offset print files -> prepare-print-ready-pdfs.

## Options that matter (Puppeteer / Playwright `page.pdf`)

| Option | Why |
| --- | --- |
| `printBackground: true` | otherwise background colours and images are dropped |
| `preferCSSPageSize: true` | let `@page { size: A4; margin: 18mm }` decide size and margins (else `format` / `margin` options win) |
| `displayHeaderFooter` + `headerTemplate` / `footerTemplate` | templates get placeholders via classes `pageNumber`, `totalPages`, `date`, `title`, `url` |
| `margin` (top and bottom) | header and footer are drawn inside the page margin; too small a margin hides them |
| `tagged`, `outline` (newer Puppeteer) | tagged PDF structure and bookmarks; check your version's defaults |

PDF output uses print media CSS by default (call `page.emulateMediaType('screen')` only if the screen styles are wanted). Playwright's `page.pdf` works only in Chromium.

## Header and footer templates

They are isolated from the page: no page CSS, no external URLs. Use inline styles with an explicit `font-size` (the default is tiny), and data URIs for logos. Example: `<div style="font-size:9px;width:100%;text-align:right;padding-right:18mm">Page <span class="pageNumber"></span> / <span class="totalPages"></span></div>`.

## Print CSS

- Keep blocks together: `tr, .line-item, figure { break-inside: avoid; }`; force breaks with `break-before: page`.
- Table headers repeat on each page when they are in `<thead>` (display: table-header-group).
- Colours: `print-color-adjust: exact; -webkit-print-color-adjust: exact;` for elements whose colour carries meaning.
- Use mm or pt units; avoid viewport units and fixed positioning for page furniture. Chrome 131+ supports `@page` margin boxes (for example `@bottom-right`) as an alternative to templates.

## Wait for content

Load with `waitUntil: 'networkidle0'` (Puppeteer) or `'networkidle'` (Playwright), or better set content directly and then `await page.evaluate(() => document.fonts.ready)` and wait for an app-defined "ready" flag when data or charts render asynchronously.

## Fonts and containers

Install the fonts the template uses plus fallback fonts for all scripts and emoji (for example Noto packages) in the image; otherwise missing glyphs and substitutions appear. Use local font files with `@font-face` rather than web fonts fetched at render time.

## Security and throughput

- Untrusted HTML can read local files or reach internal URLs (SSRF): disable JavaScript when not needed, intercept requests and allow only your asset origin, never render `file://` input, keep the Chrome sandbox on (do not use `--no-sandbox` unless the container provides isolation).
- Reuse one browser, open a fresh page (or context) per job, always close it, cap concurrency to memory; restart the browser after N jobs or on crash.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
