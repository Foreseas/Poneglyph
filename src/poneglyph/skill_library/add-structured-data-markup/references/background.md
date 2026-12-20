# Add structured data markup: background

## Notes
schema.org is a shared vocabulary; search engines support a subset and document required fields per feature. JSON-LD is Google's recommended format because it is separate from the HTML structure.

## Result format
The JSON-LD block(s) per page template, a property mapping table (property | page source field), and validation results.

## Failure cases
- Validator warnings for optional fields: fine if data does not exist; do not invent.
- Client-side rendered markup not detected: check the rendered HTML in URL Inspection.
- Multiple conflicting blocks from plugins: remove duplicates.

## Sources (checked 2026-12-17)
- Google Search Central, intro to structured data and search gallery (developers.google.com/search/docs/appearance/structured-data)
- Google Search Central, documentation updates (developers.google.com/search/updates)
- schema.org documentation (schema.org)
