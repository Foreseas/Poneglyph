# Design fillable feedback and intake forms: background

## Notes
Keeping intake fields structured avoids manual cleanup when exporting to spreadsheets or CRM tools.

## Result format
Form blueprint (section | field | type | required | validation | branch rule), privacy text, confirmation text, and test checklist.

## Failure cases
- Responses messy after launch: avoid renaming or deleting live questions (it shifts spreadsheet columns); add new questions or freeze and clone.
- Spam submissions: enable rate limits or CAPTCHA where supported.

## Sources (checked 2026-12-20)
- Google Docs Editors Help, create and configure forms (support.google.com/docs)
- Microsoft Support, create a form with Microsoft Forms (support.microsoft.com)
