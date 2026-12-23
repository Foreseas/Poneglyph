# Prepare a bilingual glossary for translation projects: background

## Notes
ISO 30042 (TBX) and localization best practices treat termbases as concept-oriented records with explicit definitions and forbidden synonyms so QA checks can flag terminology drift automatically.

## Result format
A reviewed UTF-8 CSV/XLSX bilingual glossary with formality rules, Do-Not-Translate list, and context examples ready for translators.

## Failure cases
- Target-language terms are 35% longer and break UI buttons—add a `Max Characters` column for UI strings and approve concise target equivalents.
- Two reviewers disagree on a key term—escalate to the product owner once, record the approved choice in the `Target Term` column and rejected alternatives in the `Forbidden / Avoid` column, and stop re-litigating.
- CSV corrupts umlauts or accents when opened in Excel—export as UTF-8 with BOM only if Excel double-click is required, or import explicitly as UTF-8.

## Sources (checked 2026-12-23)
- ISO 30042 TermBase eXchange (TBX) Standard Overview: https://www.iso.org/standard/62510.html
- W3C Internationalization Localization Best Practices: https://www.w3.org/International/questions/qa-i18n
- Mozilla L10n Style Guides and Glossary Standards: https://mozilla-l10n.github.io/styleguides/
