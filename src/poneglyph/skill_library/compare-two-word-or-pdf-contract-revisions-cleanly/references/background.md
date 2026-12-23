# Compare two Word or PDF contract revisions cleanly: background

## Notes
Even well-meaning counterparties accidentally alter defined terms, dates, or table totals when editing without Track Changes.

## Result format
A verified redline document plus a short table of material changes requiring sign-off or legal review.

## Failure cases
- Diff shows every line changed due to reflowed line breaks or font changes: enable 'Ignore formatting / whitespace' in the comparison settings.
- PDF is a flat scan: pair visual pixel-overlay diff (`diff-pdf --output-diff=diff.pdf old.pdf new.pdf`) with OCR text diff and manually verify material numbers and clauses.

## Sources (checked 2026-12-23)
- Microsoft Support: Compare document differences using the legal blackline option (https://support.microsoft.com/en-us/office/compare-document-differences-using-the-legal-blackline-option-dbfc7351-4022-43a2-a0c4-54d1898702a0)
- diff-pdf Visual PDF Comparison Tool (https://github.com/vslavik/diff-pdf)
