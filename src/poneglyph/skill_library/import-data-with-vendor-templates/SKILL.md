---
name: import-data-with-vendor-templates
description: "use this when importing records such as transactions, contacts, products or accounting entries into a software service and the automatic API or direct sync fails or is unreliable: downloading the vendor's official spreadsheet or CSV template, inspecting its exact columns, labels, date and number formats, filling it from source exports, choosing the right import mode, and verifying counts afterwards. Not for cleaning spreadsheet data in general."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-18"
  resources: "references/background.md"
  tags: "data, data-import, templates, csv, spreadsheet, migration"
  example-task: "Import a year of transactions into an accounting app after its API sync failed."
---
# Import data with vendor templates

## Steps
1. **Try the supported path first**; if it fails, note the error message and do not retry blindly.
2. **Download the official template** from the vendor (current version); do not reuse old copies.
3. **Inspect the template**: column names, required fields, allowed labels (exact spelling, singular/plural), date format and time zone, decimal separator, sign conventions (positive amounts, separate type column), unique IDs, encoding and delimiter.
4. **Map source data** to template columns; keep a mapping table.
5. **Transform** formats: dates as required, amounts, labels; keep IDs unique.
6. **Validate**: check required fields filled, no duplicate IDs, totals match source.
7. **Choose import mode**: e.g. full history vs incremental; wrong choice can skip older records.
8. **Test and reconcile trial rows**: import a small sample first if possible, then delete or exclude those trial rows (or verify the importer deduplicates by ID) before running the full import so they are not duplicated.
9. **Import** and read the import report (rows imported, skipped, errors).
10. **Verify**: record counts and totals against source; spot-check entries.
11. **Clean up**: delete temporary files containing sensitive data after success.

## Pitfalls
- Labels that differ slightly from allowed values.
- Dates interpreted in the wrong format.
- Duplicate imports when re-running.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
