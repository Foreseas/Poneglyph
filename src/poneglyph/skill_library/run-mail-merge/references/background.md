# Run a mail merge: background

## Notes
Word's mail merge reads data through a connection; changing the spreadsheet after connecting may require refreshing. For emails, Word sends one message per recipient through the default Outlook profile.

## Result format
Merge document set-up (data source, fields, rules, formats), a preview check list, and the output files or print settings.

## Failure cases
- Dates show as numbers: use field switches or text columns.
- Labels misaligned: select the exact label vendor/product and print a test on plain paper.
- Special characters broken from CSV: save as UTF-8 or use an Excel file.

## Sources (checked 2026-12-17)
- Microsoft Support, use mail merge for bulk email, letters, labels and envelopes (support.microsoft.com)
- Microsoft Support, format merged numbers, dates and other values (support.microsoft.com)
- LibreOffice Help, Mail Merge Wizard (help.libreoffice.org)
