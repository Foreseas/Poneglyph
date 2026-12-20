# Build HTML emails: background

## Notes
Client support varies widely; caniemail.com lists support per CSS/HTML feature and client. Frameworks such as MJML compile simple markup to email-safe tables.

## Result format
The HTML template (with inline styles), the plain-text version, and a test checklist with client results.

## Failure cases
- Broken layout in Outlook: add conditional comments (`<!--[if mso]>`) with fixed-width tables.
- Gmail clipping: remove comments and redundant styles, minify.
- Images missing: check absolute URLs and HTTPS.

## Sources (checked 2026-12-17)
- Can I email (caniemail.com)
- Google Workspace Admin Help / Gmail sender guidelines (support.google.com/a)
- MJML documentation (documentation.mjml.io)
