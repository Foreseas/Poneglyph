---
name: build-html-emails
description: "use this when you code or debug an HTML email template for newsletters or transactional mail: table-based layout, inline CSS, width around 600 px, classic Windows mail-client quirks, images off by default, dark mode, plain-text part, size limits and testing across clients. Not for writing the email text or SMTP delivery setup."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "email, html-email, email-template, responsive-email, dark-mode, frontend"
  example-task: "Build a responsive order-confirmation email that renders in Gmail, Apple Mail and classic Outlook."
---
# Build HTML emails

## When to use / not
- Use for the markup of emails.
- Not for email copy or deliverability (SPF/DKIM/DMARC) setup.

## Rules
1. **Layout with tables** (`role="presentation"`) for structure; classic Outlook for Windows renders with the Word engine and ignores flexbox, grid and many CSS properties.
2. **Inline CSS** for core styles; keep a `<style>` block only for media queries and dark mode (some clients strip it).
3. **Width**: a centred container around 600 px, fluid on mobile via `max-width` and media queries.
4. **Images**: absolute HTTPS URLs, `width`/`height` attributes, meaningful `alt` text; the email must make sense with images blocked.
5. **Buttons**: "bulletproof" buttons from styled table cells or links, not images.
6. **Fonts**: web fonts are not supported everywhere; always set a fallback stack.
7. **Dark mode**: test it; use `<meta name="color-scheme" content="light dark">` and `@media (prefers-color-scheme: dark)` where supported; avoid transparent logos that vanish on dark backgrounds.
8. **Size**: Gmail clips messages over about 102 KB of HTML; keep code lean.
9. **Plain-text alternative** (multipart/alternative) and a visible unsubscribe link for marketing mail.
10. **Test** in real clients or a preview service; send test emails to Gmail, Outlook, Apple Mail.

## Pitfalls
- Background images and SVG have patchy support.
- JavaScript does not run in email; HTML `<form>` support varies widely across clients, so check current client support (e.g. caniemail.com) and link to a hosted web form as a reliable fallback.
- Copying a website stylesheet; email needs its own minimal CSS.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
