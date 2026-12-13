---
name: generate-accessible-pdf-documents
description: "use this when generating invoices or reports from HTML and checking PDF/UA-1. Preserve tagged headings, table headers, reading order, font embedding, Unicode text, language and title metadata through the final export."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "accessible-pdf, pdf-ua, tagged-pdf, weasyprint, verapdf, accessibility"
  example-task: "Generate a tagged invoice with accessible line items and verify it with a PDF/UA checker and screen reader."
---

# Generate accessible PDF documents

## When to use

Use for newly generated documents with a semantic source. Existing scans need text recognition and structural remediation. Select the contracted accessibility profile before choosing a renderer. Archival requirements need separate checks.

## Prerequisites

Example uses WeasyPrint 66.0 with `pdf/ua-1` output, local embeddable fonts, Poppler utilities and a veraPDF build listing `ua1` in `verapdf -l`. Use an accessible reader and assistive technology for manual review.

## Decision table

| Situation | Action |
| --- | --- |
| Narrative report | Use a single logical source order, hierarchical headings, lists and descriptive links. Add navigation for long reports. |
| Invoice or data table | Use real rows and cells, column and row headers, explicit units and a readable total. Simplify complex spans. |
| Meaningful graphic | Supply equivalent text and a data table or description for charts. Decorative graphics should become artifacts. |
| Renderer drops required tags | Change the template or renderer, or remediate the final PDF and revalidate it. A metadata declaration alone cannot restore structure. |

## Steps / commands

1. Run `weasyprint --version`, `weasyprint --help` and `verapdf -l`. Verify fonts cover every currency, language and symbol. Use trusted templates, escape inserted values and restrict renderer access to approved resources.
2. Save this minimal source as `invoice.html`. Keep source order aligned with intended reading order. Make the heading and currency meaningful without color or spatial alignment.

```html
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"><title>Invoice for service hours</title>
  <style>body { font: 12pt sans-serif; } th, td { padding: .4em; }</style>
</head>
<body>
  <h1>Invoice for service hours</h1><h2>Line items</h2>
  <table>
    <thead><tr><th scope="col">Service</th><th scope="col">Hours</th>
      <th scope="col">Amount (EUR)</th></tr></thead>
    <tbody><tr><th scope="row">Maintenance</th><td>2</td><td>100.00</td></tr></tbody>
  </table>
  <p>Total due in euros: 100.00</p>
</body></html>
```

3. Render to a new file. Run the checks on the final bytes after merging, stamping, optimizing or signing if any of these are part of delivery.

```sh
weasyprint invoice.html --pdf-variant=pdf/ua-1 invoice.pdf
pdfinfo invoice.pdf
pdfinfo -struct-text invoice.pdf
pdffonts invoice.pdf
verapdf -f ua1 --format xml invoice.pdf > validation.xml
```

4. Check for title, document language, title display preference, PDF/UA identification metadata, a structure tree and embedded fonts. Inspect `H1`, `H2`, `Table`, `TR`, `TH` and `TD` relationships. In the report require the intended profile, a completed validation and `isCompliant="true"`.
5. Navigate by heading and table cell with a screen reader. Verify row and column announcements, amount pronunciation, link purpose, tab order, contrast, zoom and text selection. Repeat with page breaks, long descriptions and non-ASCII text.

## Pitfalls

- Visual bold text has no heading semantics. CSS positioning can put a total before its items in the tag tree. Repeated headers and footers must not interrupt reading on each page.
- `Tagged: yes` and an automated pass leave human checks outstanding. A missing explicit ToUnicode map warrants text tests. Verify copied characters and spoken values against the source.

## Result format and failure cases

See [references/background.md](references/background.md).

Sources: see [references/background.md](references/background.md).
