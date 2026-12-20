---
name: design-fillable-feedback-and-intake-forms
description: "use this when building an online registration, intake, booking or feedback form in tools like Google Forms, Microsoft Forms or similar form builders: defining required vs optional fields, branching logic, input validation, privacy notice and consent, confirmation message, and exporting structured responses to a spreadsheet. Not for designing research surveys or fillable PDFs."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "office, online-forms, intake-form, registration, branching, data-collection"
  example-task: "Build a workshop registration form with dietary options, invoice fields only for business attendees, and a clear privacy notice."
---
# Design fillable feedback and intake forms

## When to use / not
- Use for operational web forms (registrations, requests, feedback).
- Not for research questionnaires (see design-survey-questionnaires) or PDF forms (make-pdf-forms-fillable).

## Steps
1. **Ask only what you will use**: every extra field lowers completion; mark only truly essential fields as required.
2. **Choose the right field type**: multiple choice / dropdown for clean reporting, checkboxes for multi-select, date picker for dates, short text for names/emails, paragraph only for open notes.
3. **Add branching logic** so irrelevant sections stay hidden (e.g. show billing address only if "Need invoice" = Yes).
4. **Set validation** on emails, numbers and dates; write a helpful custom error hint.
5. **Privacy and consent**: state who collects the data, purpose, retention and link to the privacy notice; keep marketing opt-in as a separate, unticked checkbox.
6. **Confirmation message**: state what happens next and when, plus a contact email; enable response receipts if helpful.
7. **Test end-to-end**: submit every branch, inspect the linked spreadsheet columns, and check mobile layout.

## Pitfalls
- Free-text fields where a dropdown was needed, making spreadsheet filtering painful.
- Turning on "collect emails / require login" by accident so external users cannot open the form.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
