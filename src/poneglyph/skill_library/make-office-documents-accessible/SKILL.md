---
name: make-office-documents-accessible
description: "use this when a Word document, PowerPoint deck or Excel workbook (or the PDF exported from it) must be usable with screen readers and keyboard, for example for public bodies, schools, customers or the European Accessibility Act: real heading styles, alt text, simple tables with header rows, slide titles and reading order, meaningful link text, colour and contrast, document language and title, running the built-in accessibility checker, and exporting a tagged PDF. Not for web pages or app widgets (build-accessible-custom-widgets) and not for PDFs generated from HTML code (generate-accessible-pdf-documents)."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-17: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "office, accessibility, barrierefreiheit, word, powerpoint, excel, tagged-pdf, accessibility-checker, screen-reader"
  example-task: "Our 40-slide training deck and the matching Word handout will be published by a city administration and must pass their accessibility check. What do we fix and how do we export the PDF?"
---

# Make office documents accessible

## When to use / not

Use for authoring in Microsoft 365 Word, PowerPoint and Excel (similar steps in LibreOffice). Not for web code. Target: WCAG 2.1/2.2 AA as used by EN 301 549 and PDF/UA for the exported PDF.

## Word

- Structure with **built-in heading styles** (Heading 1-3 in order), not bold or bigger text. Use real lists, the Title style once, and page breaks instead of empty paragraphs.
- Alt text for every informative image, chart and SmartArt; mark decorative ones as decorative. Prefer images "in line with text"; floating objects often get a wrong reading order.
- Tables: simple grid, first row marked as **header row that repeats**, no merged or split cells, no empty rows or columns for spacing, no tables for layout.
- Links: descriptive text ("Application form (PDF)"), not "click here" or bare URLs.
- Set document language (and language of foreign passages) and fill the document title in File > Info > Properties.

## PowerPoint

- Every slide has a **unique title** (hide it off-slide if the design needs it, it still is read).
- Use layouts' placeholders; content added in free text boxes may be missed or read out of order. Fix the order in the **Reading Order pane** (Review > Check Accessibility > Reading Order Pane) or the Selection Pane, which lists objects in reverse: a screen reader reads its list from the bottom up.
- Alt text for images and charts; videos with captions; avoid information conveyed by animation only.

## Excel

- Name each sheet meaningfully, delete empty sheets, start data at A1, use **Format as Table** with a header row, no merged cells, alt text for charts.

## All formats

- Contrast at least 4.5:1 for normal text (3:1 for large text); never colour alone to convey meaning.
- Run **Review > Check Accessibility** (Accessibility Checker) and fix errors and warnings; it does not catch everything (reading order, quality of alt text, colour meaning).

## Export to PDF

- Word/PowerPoint on Windows: File > Save As (or Export) > PDF > Options > **"Document structure tags for accessibility"** checked; for Word also "Create bookmarks using headings". **Print to PDF** produces an untagged PDF: never use it for accessible output.
- Check the PDF with a validator (e.g. PAC for PDF/UA) and a screen reader; complex documents may need tag fixes in Acrobat.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
