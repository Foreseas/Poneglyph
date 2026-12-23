---
name: standardize-iso-8601-file-naming-across-project-archives
description: "use this when establishing a sortable, cross-platform file-naming convention using YYYY-MM-DD dates, ASCII characters, and explicit version tags for project or personal archives. Not for Git commit conventions or database primary keys."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "office, file-naming, iso-8601, archiving, organization"
  example-task: "Define and apply an ISO 8601 file-naming rule to standardize 200 mixed project documents and scanned receipts."
---
# Standardize ISO 8601 file naming across project archives

## When to use / not
- Organizing shared project deliverables, financial records, or long-term archives so files sort chronologically by name everywhere.
- Automated CMS asset pipelines that require UUID filenames or source-code repositories managed by language conventions.

## Steps
1. Define a consistent 3-to-4-part pattern: `YYYY-MM-DD_project-or-entity_document-type_v01.ext` (for example, `2026-11-15_acme-corp_signed-contract_v01.pdf`).
2. Always use ISO 8601 dates (`YYYY-MM-DD`) at the start when chronological sorting matters, so alphabetical order equals chronological order.
3. Restrict characters to lowercase ASCII letters, digits, hyphens (inside tokens), and underscores (between tokens); avoid spaces, umlauts, and OS-reserved symbols.
4. Use zero-padded version numbers (`v01`, `v02`, `v10`) and strictly lowercase status tags (`_final`, `_signed`) only for immutable released files—never `final_v2_REAL`.
5. Check FULL nested path lengths (including sync root + folders + filename) against OS/cloud limits (e.g., Windows 260-char path ceiling) and pre-check for target filename collisions BEFORE renaming.
6. Save a reversible old->new rename mapping log, dry-run batch renames on a test copy first, and document the pattern in a short root README.

## Pitfalls
- Using local date formats (`12-03-2026` or `03.12.26`), which sort out of order and confuse US vs. European readers.
- Leaving spaces or special characters (`&`, `#`, `%`, `/`) that break URLs, cloud sync, and shell scripts.
- Omitting zero-padding on numbers (`v1`, `v2`, `v10`), causing `v10` to sort before `v2`.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
