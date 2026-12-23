# Configure HSTS with a safe phased rollout: background

## Notes
Once a browser caches a long HSTS policy (or ships it in the preload list), users cannot click through certificate errors on that domain or its subdomains.

## Result format
Browser-enforced HTTPS-only transport without breaking legacy subdomains during rollout.

## Failure cases
- Subdomain breaks after enabling `includeSubDomains`: **restore valid HTTPS on the affected host immediately**; sending `max-age=0` only clears cached policy for visitors who subsequently complete a successful HTTPS visit to the issuing host, and it cannot clear independent child-subdomain policies or browser preload lists.
- Preload submission rejected: ensure HTTP redirects to HTTPS on the same host first, `max-age >= 31536000`, and both `includeSubDomains` and `preload` are present on the apex.

## Sources (checked 2026-12-23)
- IETF RFC 6797: HTTP Strict Transport Security (HSTS) (https://datatracker.ietf.org/doc/html/rfc6797)
- MDN Web Docs: Strict-Transport-Security Header (https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Strict-Transport-Security)
