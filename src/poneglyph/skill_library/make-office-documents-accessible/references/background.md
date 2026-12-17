# Background: accessible office documents

## Notes
- Microsoft Support: "Make your Word documents accessible to people with disabilities", "Make your PowerPoint presentations accessible", "Make your Excel documents accessible", "Improve accessibility with the Accessibility Checker", and "Create accessible PDFs" (option "Document structure tags for accessibility" in the PDF options of Save As).
- WCAG 2.2 success criteria 1.1.1 (non-text content), 1.3.1 (info and relationships), 1.3.2 (meaningful sequence), 1.4.1 (use of colour), 1.4.3 (contrast 4.5:1, 3:1 for large text), 2.4.2 (page titled), 2.4.4 (link purpose), 3.1.1/3.1.2 (language).
- EN 301 549 chapter 10 applies WCAG criteria to non-web documents; the European Accessibility Act (Directive (EU) 2019/882) applies to many products and services from 28 June 2025; public sector bodies follow Directive (EU) 2016/2102.
- PDF/UA-1 (ISO 14289-1) and the free PDF Accessibility Checker (PAC) from the PDF/UA Foundation (axes4) for validation.
- Print-to-PDF drivers produce untagged PDFs because they receive only rendered pages.

## Result format
A fix list grouped by file and severity (blocker, important, nice-to-have), then export settings and the verification steps.

## Failure cases
- Mac Office versions: some export paths produce fewer tags; export on Windows or via the online version if the check fails.
- Scanned documents: need OCR and full re-tagging; often faster to recreate the source.
- Complex forms or multi-column layouts: plan extra manual tag work in Acrobat or recreate as HTML.

## Sources (checked 2026-12-17)
- Microsoft Support accessibility articles for Word, PowerPoint, Excel and the Accessibility Checker.
- W3C WCAG 2.2 Recommendation.
- ETSI EN 301 549 V3.2.1, chapter 10.
- ISO 14289-1 (PDF/UA-1).
