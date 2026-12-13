# Generate accessible PDF documents: result format and failure cases

## Result format

Deliver the PDF, profile and tool versions, validation result and manual check record. Confirm the total and reading sequence survive final processing. Document unresolved failures and withhold a conformance claim until they are addressed.

## Failure cases

- If symbols disappear or copy incorrectly, install an embeddable font with those glyphs, rebuild and retest extraction. Avoid converting text to outlines.
- If a header loses its association, simplify the table, check the exported tags and repair the source or tagging pipeline. Revalidate every regenerated artifact.

## Sources

- [WeasyPrint 66.0 PDF/UA generation](https://doc.courtbouillon.org/weasyprint/v66.0/common_use_cases.html)
- [veraPDF profiles and validation](https://docs.verapdf.org/cli/validation/)
- [PDF/UA-1 human and machine checks, Matterhorn Protocol 1.1](https://pdfa.org/resource/the-matterhorn-protocol/)
- [PDF tab and reading order checks](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF3)
- [PDF table checks](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF6)
- [Font inspection](https://manpages.debian.org/stable/poppler-utils/pdffonts.1.en.html)
- [PDF heading checks](https://www.w3.org/WAI/WCAG22/Techniques/pdf/PDF9)
