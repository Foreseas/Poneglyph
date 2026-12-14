# Background: headless Chrome PDFs

## Notes
Chromium's printing path (DevTools Page.printToPDF, wrapped by Puppeteer and Playwright as page.pdf) lays out the document with print media styles and paginates it. Header and footer templates are rendered in a separate context and only support the documented placeholder classes. CSS Paged Media support in Chromium is partial; @page size and margins are supported, and page margin boxes shipped in Chrome 131. Puppeteer added options for tagged PDFs and document outlines in recent versions; the generated tags are a starting point, not a PDF/UA guarantee.

## Result format
The page.pdf options, the print CSS block, the wait strategy, the container font list, and a test PDF checked for page breaks, header and footer, colours and embedded fonts (pdffonts).

## Failure cases
- Blank or half-rendered pages: the PDF was taken before data or fonts loaded; wait for an explicit ready signal.
- Header text missing: margins too small or font-size not set in the template.
- Very long tables become slow or crash: paginate the data server-side or split into several documents and merge.

## Sources (checked 2026-12-14)
- Chrome DevTools Protocol: Page.printToPDF.
- Puppeteer API: Page.pdf and PDFOptions; Playwright API: page.pdf.
- MDN: @page, break-inside, break-before, print-color-adjust; Chrome 131 release notes (CSS page margin boxes).
