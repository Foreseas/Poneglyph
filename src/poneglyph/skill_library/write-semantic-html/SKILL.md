---
name: write-semantic-html
description: "use this when writing or reviewing HTML for a web page so that structure is meaningful and accessible: choosing elements such as header, nav, main, section, article, aside and footer, correct heading levels, lists, buttons vs links, labels for inputs, tables with headers, language attribute, and checking with validators. Not for CSS styling or ARIA widgets."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "frontend, semantic-html, accessibility, html, web, structure"
  example-task: "Refactor a div-based page into semantic HTML with proper headings."
---
# Write semantic HTML

## Steps
1. **Document basics**: `<!doctype html>`, `<html lang="en">`, `<meta charset="utf-8">`, `<title>`, viewport meta.
2. **Landmarks**: `<header>`, `<nav>`, `<main>` (one per page), `<aside>`, `<footer>`; `<section>` with heading, `<article>` for self-contained content.
3. **Headings**: one `<h1>`, nested levels without skipping; do not choose heading levels for size.
4. **Text**: `<p>`, lists `<ul>/<ol>`, `<blockquote>`, `<time datetime>`.
5. **Links vs buttons**: `<a href>` navigates; `<button>` performs actions.
6. **Images**: `alt` text (empty alt for decorative images).
7. **Forms**: `<label for>` linked to inputs, `<fieldset>`/`<legend>` for groups (see write-accessible-forms-and-errors).
8. **Tables**: `<th scope>`, `<caption>` for data tables.
9. **Validate**: W3C validator, accessibility checks, keyboard navigation.

## Pitfalls
- Div soup without landmarks.
- Click handlers on divs.
- Multiple `<main>` elements.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
