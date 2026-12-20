---
name: run-mail-merge
description: "use this when creating personalised correspondence, labels, envelopes, certificates or mailings from a spreadsheet list with Word, LibreOffice or Google Docs add-ons: preparing the data source, inserting merge fields, formatting dates and numbers correctly, conditional text, previewing, test runs and output to PDF or print. Not for newsletter tools."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "office, mail-merge, word, correspondence, labels, personalization"
  example-task: "Create 80 personalised invitation letters and address labels from an Excel guest list."
---
# Run a mail merge

## Steps
1. **Prepare the data**: one header row with clear field names (FirstName, Street, PostCode), one record per row, no merged cells, clean data (see clean-spreadsheet-data). Keep postcodes and IDs as text to keep leading zeros.
2. **Start the merge**: Word: **Mailings > Start Mail Merge** (letters, emails, envelopes, labels) → **Select Recipients > Use an Existing List**. LibreOffice: **Tools > Mail Merge Wizard** with a registered data source.
3. **Filter and sort** recipients in the merge dialog if needed.
4. **Insert fields** where text varies; use the address block and greeting line helpers or individual fields.
5. **Formats**: Word often shows numbers and dates in raw form. Fix with field switches, e.g. `{ MERGEFIELD Date \@ "dd.MM.yyyy" }` or `{ MERGEFIELD Amount \# "#,##0.00" }` (toggle field codes with Alt+F9), or format as text in the source.
6. **Conditional text**: Rules > If…Then…Else (e.g. salutation by a field).
7. **Preview** several records, including the longest names and empty fields.
8. **Test**: merge 2–3 records to a new document or PDF; for emails send tests to yourself.
9. **Finish**: merge to a new document (to check) then print or save as PDF; for labels choose the exact label product number.

## Pitfalls
- Blank lines from empty fields (use address block or conditional fields).
- Wrong list sheet selected.
- Emails via merge from the wrong account or without opt-in for marketing.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
