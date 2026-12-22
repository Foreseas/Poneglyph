# Archive and name digital documents: background

## Notes
A leading `YYYY-MM-DD` prefix guarantees chronological sorting when sorted by filename, without relying on fragile filesystem modification timestamps.

## Result format
Archive blueprint: top-level folder tree, filename template with examples, scan/OCR settings, retention table and 3-2-1 backup test schedule.

## Failure cases
- Existing archive has thousands of messy files: do not stall trying to rename everything retroactively — apply the new standard to all new files and the current year first, then clean legacy folders incrementally.
- Cloud sync deletes a file everywhere after accidental local deletion: ensure off-site backup uses versioned/immutable snapshots, not just two-way folder sync.

## Sources (checked 2026-12-20)
- ISO 19005 (PDF/A) & ISO 8601 Date Format Overview (iso.org)
- BSI (DE), Datensicherung und 3-2-1-Regel (bsi.bund.de)
- Primary guidance reference: https://www.bundesfinanzministerium.de/Content/DE/FAQ/e-rechnung.html
