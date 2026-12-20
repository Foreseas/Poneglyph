# Implement dark mode: background

## Notes
prefers-color-scheme is a Media Queries Level 5 feature supported in all major browsers; light-dark() became widely available in 2024. Persisting the choice client-side means the server cannot render it unless stored in a cookie.

## Result format
CSS token sets for both themes, the toggle script, a list of assets needing dark variants, and a test checklist.

## Failure cases
- Flash on load: move the theme script inline into head before stylesheets.
- Third-party widgets stay light: accept or wrap in a light surface.
- Server-rendered app: store the choice in a cookie to render the correct class on the server.

## Sources (checked 2026-12-17)
- MDN, prefers-color-scheme, color-scheme and light-dark() (developer.mozilla.org)
- web.dev, prefers-color-scheme: hello darkness (web.dev/articles/prefers-color-scheme)
- W3C WCAG 2.2 SC 1.4.3 contrast minimum (w3.org)
