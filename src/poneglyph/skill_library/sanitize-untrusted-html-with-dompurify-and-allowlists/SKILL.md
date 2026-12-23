---
name: sanitize-untrusted-html-with-dompurify-and-allowlists
description: "use this when rendering user-authored rich text or Markdown-to-HTML safely in web apps using strict allowlist sanitization (DOMPurify / server-side HTML sanitizers) and defense-in-depth CSP to prevent XSS. Not for plain-text fields that should simply be escaped."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, xss, dompurify, html-sanitization, web-security"
  example-task: "Configure DOMPurify with a tight tag/attribute allowlist and safe URL schemes for rendering Markdown comments."
---
# Sanitize untrusted HTML with DOMPurify and allowlists

## When to use / not
- Your application must render rich HTML (from Markdown, WYSIWYG editors, or email previews) supplied by untrusted users.
- Plain-text strings—never use an HTML sanitizer when `textContent` or framework auto-escaping (`{{ text }}`) suffices.

## Steps
1. Avoid rendering raw HTML whenever possible: default to plain text (`textContent`) or safe structured JSON AST rendering; use HTML sanitization ONLY where rich formatting is genuinely required.
2. Never write regex-based HTML strip/blocklist filters—HTML parsing quirks and mutation XSS (mXSS) bypass regexes trivially. Use a maintained parser-based allowlist sanitizer (DOMPurify in browsers, `nh3`/`bleach`-replacement or `bluemonday` on the server).
3. Configure a minimal explicit ALLOWLIST of tags and attributes (`ALLOWED_TAGS: ['p','b','i','em','strong','a','ul','ol','li','code','pre','blockquote']`, `ALLOWED_ATTR: ['href','title']`) AND explicitly set `ALLOW_DATA_ATTR: false` and `ALLOW_ARIA_ATTR: false` so unwanted `data-*` / `aria-*` attributes are not silently permitted.
4. Centralize sanitization in one wrapper that enforces URL protocol checks (strictly `https:`, `http:`, `mailto:`, plus explicit policy on relative URLs via `ALLOWED_URI_REGEXP`), forces `rel="noopener noreferrer"` on external links, and includes unit tests verifying the actual parsed/rendered DOM output.
5. Sanitize right before the final DOM sink (not before Markdown conversion or template string concatenation, which can re-introduce unsafe markup), and keep DOMPurify updated promptly.
6. Layer defense-in-depth: deploy a strict Content-Security-Policy (`script-src 'nonce-...'`, no `'unsafe-inline'`) and Trusted Types (`require-trusted-types-for 'script'`) where supported.

## Pitfalls
- Sanitizing Markdown BEFORE converting it to HTML—the Markdown parser can emit raw HTML or `javascript:` links afterward.
- Enabling `ADD_TAGS: ['svg', 'math', 'style']` or `ALLOW_UNKNOWN_PROTOCOLS: true`, which re-opens mXSS and CSS-injection vectors.
- Sanitizing on the server with one HTML parser and mutating/re-parsing the string again in client code before `innerHTML`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
