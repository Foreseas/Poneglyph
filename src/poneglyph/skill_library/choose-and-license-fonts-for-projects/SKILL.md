---
name: choose-and-license-fonts-for-projects
description: "use this when someone picks typefaces for a brand, logo, document template, presentation, print product, ebook, app or web project and needs to know whether the font licence allows that use: desktop, web, app, ebook and broadcast licences, embedding permission flags that decide PDF export, what the SIL Open Font License permits, free-for-personal-use traps, system and subscription fonts, self-hosting instead of loading from third-party font servers in the EU, plus readable sizes, line length, glyph coverage and pairing. Not for web font loading performance (load-web-fonts-efficiently)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "design, typography, font-licensing, schriftlizenz, open-font-license, webfont, pdf-embedding, typeface-pairing, corporate-design"
  example-task: "A startup bought a desktop licence for a commercial typeface for its logo and wants to use the same font online, in its mobile app and in PDF invoices. What is allowed?"
---

# Choose and license fonts for projects

## When to use / not

Use when choosing fonts or checking whether a planned use is licensed. Not for font loading and caching in browsers (load-web-fonts-efficiently). Licences differ per foundry: the EULA text decides; this is general guidance, not legal advice.

## Licence types (commercial foundries)

| Use | Licence usually needed | Typical metric |
| --- | --- | --- |
| Install on computers: print, PDFs, static images, logos | desktop | number of users or computers |
| Self-hosted on your own web server (@font-face, woff2) | web | monthly page views or domains |
| Bundled inside an app or game | app / embedding | number of apps or installs |
| Ebooks, digital magazines | ePub / digital publication | titles |
| TV, film, streaming, ads | broadcast | productions |
| Font inside a product others edit (template, SaaS editor, print-on-demand) | server or extended licence | case by case |

Converting a desktop font to woff2 for online use, or shipping the font file to a client or printer who has no licence, is usually **not allowed**. A logo made from the font is generally fine, but check clauses on trademark registration.

## Embedding flags (OpenType OS/2 fsType)

Installable or editable: embed freely. Preview & Print: may be embedded in PDF for viewing and printing. **Restricted**: must not be embedded, exports may fail or turn text into images. "No subsetting" and "bitmap only" bits also exist. Check in the font's properties or a font tool before choosing a font for PDF output.

## Open and free fonts

- **SIL Open Font License 1.1** (most Google Fonts): commercial use, embedding in PDFs, apps and web pages, modification allowed; you may not sell the font file alone; modified versions must not use Reserved Font Names. Apache 2.0 and Ubuntu Font Licence are similarly permissive.
- "Free for personal use" fonts from download sites: commercial use needs a paid licence; many are incomplete (no umlauts, no euro sign).
- System fonts (Arial, Calibri, Segoe UI, San Francisco, Helvetica on Mac) may be used and embedded in documents, but their files may not be self-hosted as web fonts or bundled in apps without a separate licence.
- Subscription fonts (e.g. Adobe Fonts): allowed in projects while the plan is active; you may not send the font files to others; web use only through the service's own hosting.

## Privacy

Loading fonts from a third-party font server (e.g. fonts.googleapis.com) sends visitors' IP addresses to that provider; a German court awarded damages for this in 2022. Self-host OFL fonts instead.

## Choosing

- Check glyph coverage for all languages needed (ä ö ü ß ẞ, accents, euro sign, figures, small caps if used) and the weights and italics you need.
- Body text: about 16 px on screens, 9-12 pt in print; line length about 45-75 characters; line height 1.3-1.6.
- At most two families (one for headings, one for text) is usually enough; pair by contrast (serif with sans) or use one superfamily.

## Output

Font recommendation, licence check per use (table), what must be bought, and fallbacks.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
