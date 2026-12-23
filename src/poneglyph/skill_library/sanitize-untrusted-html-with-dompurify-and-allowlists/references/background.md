# Sanitize untrusted HTML with DOMPurify and allowlists: background

## Notes
Even with a strong sanitizer, strict CSP with nonces and `HttpOnly` session cookies limits the blast radius if a novel browser-parser mXSS bug is ever discovered.

## Result format
Centralized sanitizer wrapper with explicit tag/attribute/protocol allowlist, unit tests covering XSS payloads (`<img onerror>`, `javascript:` links, mXSS), and paired CSP header.

## Failure cases
- DOMPurify runs in Node.js SSR without a DOM—pass a current, maintained `JSDOM` window (`createDOMPurify(new JSDOM('').window)`) or use a native server sanitizer (`sanitize-html` / `nh3`) with matching allowlists and DOM-level XSS regression tests.
- Sanitizer strips legitimate `target="_blank"` links—hook `afterSanitizeAttributes` in DOMPurify to allow `target="_blank"` ONLY alongside `rel="noopener noreferrer"`.
- Rich-text email preview needs isolated CSS—render inside a sandboxed `<iframe sandbox="" srcdoc="...">` (no `allow-scripts` and no `allow-same-origin`).

## Sources (checked 2026-12-23)
- OWASP Cross Site Scripting Prevention Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html
- DOMPurify Official Repository and Security Configuration Docs: https://github.com/cure53/DOMPurify
- MDN Web Docs Trusted Types API and XSS Mitigation: https://developer.mozilla.org/en-US/docs/Web/API/Trusted_Types_API
