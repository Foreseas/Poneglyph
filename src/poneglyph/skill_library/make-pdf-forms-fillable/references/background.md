# Make PDF forms fillable: background

## Notes
PDF interactive forms use AcroForm; PDF 2.0 deprecates the older XFA format. Accessibility: PDF/UA requires form fields to have descriptions and a logical tab order.

## Result format
The fillable PDF, a field list (name | type | required | tooltip), and test results per viewer.

## Failure cases
- Fields not detected: add them manually.
- Users cannot save: provide instructions for a desktop reader.
- Accessibility required: check with an accessibility checker and screen reader.

## Sources (checked 2026-12-18)
- ISO 32000-2 (PDF 2.0) / Adobe PDF reference on interactive forms (opensource.adobe.com/dc-acrobat-sdk-docs)
- LibreOffice Help, PDF export options and form controls (help.libreoffice.org)
- Adobe Acrobat Help, create and distribute PDF forms (helpx.adobe.com)
