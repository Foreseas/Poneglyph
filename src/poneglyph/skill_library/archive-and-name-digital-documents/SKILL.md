---
name: archive-and-name-digital-documents
description: "use this when setting up a long-term digital filing system for personal or small-business PDFs, scans, invoices and contracts: designing a flat folder taxonomy, ISO-date file naming conventions, OCR/PDF-A archival standards, retention schedules and 3-2-1 backup verification. Not for physical paper filing cabinets alone."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "productivity, archiving, file-naming, documents, backups, organization"
  example-task: "Design a consistent digital folder taxonomy, ISO naming convention and 3-2-1 backup routine for 10 years of household and small-business PDFs."
---
# Archive and name digital documents

## When to use / not
- Use for creating a searchable, durable digital archive and file-naming standard that stays usable across devices and years.
- Not for sorting physical paper mail trays without a digital workflow (see organize-personal-documents).

## Steps
1. **Use one universal file-naming pattern**: `YYYY-MM-DD_SenderOrEntity_Topic_DocType.ext` (e.g. `2026-12-15_Allianz_HomeInsurance_Policy.pdf`) — ASCII letters, digits, hyphens/underscores only, no spaces or special characters (`/:*?<>|`) so paths never break across OSes.
2. **Keep folder depth shallow (2–3 levels max)**: organize by durable life/business domains (`01_Identity`, `02_Housing`, `03_Finance_Tax`, `04_Insurance`, `05_Health`, `06_Work`, `07_Contracts`) rather than fragile year-first hierarchies that scatter one contract across five folders.
3. **Store archival files in open, durable formats (and keep original e-invoices)**: prefer searchable OCR PDF/A (ISO 19005) for scanned documents, PNG/TIFF/JPEG for photos and CSV/ODF alongside spreadsheets — and always retain original structured e-invoices (e.g. XRechnung XML / ZUGFeRD) unchanged alongside any visual/OCR copy for statutory tax retention.
4. **Run OCR on every scan at intake**: ensure scanned paper bills and contracts have an embedded text layer so full-text desktop search finds any invoice number or keyword instantly.
5. **Process intake on a fixed cadence**: drop new downloads/scans into one `00_Inbox` folder and rename/file weekly in 10 minutes so the backlog never snowballs.
6. **Apply statutory retention tags**: mark tax/business records with their retention expiry year (e.g. in Germany 8 years for invoices/booking vouchers since BEG IV 2025, 10 years for books/annual statements under § 147 AO / § 257 HGB; verify local law).
7. **Enforce and test 3-2-1 backups**: 3 copies, 2 media types, 1 encrypted off-site/cloud copy — perform a 5-minute test restore every 6 months.

## Pitfalls
- Naming files `scan001.pdf` or `invoice_final_v2.pdf` without dates or entity names.
- Deeply nested 7-level folders that hit Windows path-length limits and make filing too slow to maintain.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
