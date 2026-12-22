# Clean and reconcile CSV exports: background

## Notes
Reconciling control totals before and after cleaning is the fastest safeguard against silent data truncation or sign-flip bugs.

## Result format
Cleaning log (encoding/delimiter fixes, normalization rules, deduplication count, before/after control-total reconciliation table).

## Failure cases
- Unescaped quotes or stray newlines break row alignment: parse with a strict RFC 4180 parser (Python `csv` / pandas / DuckDB `read_csv`) and quarantine malformed lines to inspect manually.
- Two exports overlap by 3 days with slightly different descriptions: deduplicate using bank transaction IDs or exact posting-date + amount + reference hashes rather than full-row string equality.

## Sources (checked 2026-12-20)
- IETF RFC 4180, Common Format and MIME Type for CSV Files (datatracker.ietf.org/doc/html/rfc4180)
- W3C, Model for Tabular Data and Metadata on the Web (w3.org/TR/tabular-data-model)
