---
name: make-pdf-forms-fillable
description: "use this when you create or repair a fillable PDF form with text fields, check boxes, radio buttons, dropdowns and signature fields, using LibreOffice, Acrobat or similar tools, including tab order, field names, required fields, flattening for submission and accessibility of form fields. Not for web forms or for converting documents to PDF."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "office, pdf-forms, fillable, acroform, forms, accessibility"
  example-task: "Turn a membership application PDF into a fillable form with name, address, check boxes and a date field."
---
# Make PDF forms fillable

## When to use / not
- Use for PDF forms people fill in on screen.
- Not for web forms (see write-accessible-forms-and-errors).

## Steps
1. **Design the layout** in a word processor or LibreOffice Writer: labels, lines, boxes for check marks.
2. **Add fields** with the form controls:
   - LibreOffice: View > Toolbars > Form Controls, enable Design Mode, insert text box/check box/option button/list box, then export as PDF with "Create PDF form".
   - Acrobat: Prepare Form detects fields automatically; review each.
3. **Name fields** uniquely and descriptively (`first_name`, `email`); give each a tooltip/description for screen readers.
4. **Types**: text (single/multi-line), check box (independent), radio buttons (one group name, different export values), dropdown, date, signature.
5. **Required fields** marked visually (asterisk) and in the field properties.
6. **Tab order** follows reading order.
7. **Test** in several readers (browser viewer, Acrobat Reader, mobile); some viewers handle forms poorly.
8. **Preserve originals before flattening**: check the recipient's submission rules first (many agencies require an interactive or digitally signed PDF, and flattening destroys digital signatures and form data); always keep the original interactive/signed file and flatten only a separate copy when explicitly appropriate.

## Pitfalls
- Auto-detection creates wrong field types or misses check boxes.
- Radio buttons accidentally independent because of different group names.
- Browser PDF viewers may not save filled values; tell users to use a desktop reader.
- Form calculations and scripts are unsupported in many viewers.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
