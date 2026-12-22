# Set up Content Security Policy with hashes or nonces: background

## Notes
Note that style attributes (style="...") break under strict style-src unless converted to CSS classes (or handled carefully), whereas static <script> tags hash cleanly.

## Result format
Enforced CSP header text, hash/nonce generation method, tested routes checklist and automated header assertion test.

## Failure cases
- Third-party font or analytics breaks after enforcement: whitelist only the exact minimal origin needed (avoid broad * or https: wildcards) or self-host the asset.
- Dynamically templated inline script breaks hash on user data: move dynamic values into a non-executable JSON data element or data-* attributes read by an external script.

## Sources (checked 2026-12-22)
- MDN Web Docs Content Security Policy (CSP) guide (developer.mozilla.org)
- OWASP Content Security Policy Cheat Sheet (cheatsheetseries.owasp.org)
