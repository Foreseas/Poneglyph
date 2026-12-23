# Use Subresource Integrity hashes for CDN scripts: background

## Notes
Even better than CDN + SRI for mission-critical dependencies is bundling and self-hosting verified packages from your own origin.

## Result format
Pinned, CORS-verified third-party script and stylesheet tags protected by `sha384` Subresource Integrity hashes.

## Failure cases
- Browser console reports `Failed to find a valid digest in the 'integrity' attribute`: the unencoded response payload changed (unpinned URL, CDN minification/rewriting, or hash computed on a different file/encoding)—normal HTTP transport compression (`gzip`/`br`) is decoded before SRI hashing, so re-fetch the decoded bytes and verify version pinning.
- Browser blocks script with CORS error after adding `crossorigin="anonymous"`: the external host does not send `Access-Control-Allow-Origin`—host the asset on your own origin instead.

## Sources (checked 2026-12-23)
- W3C Recommendation: Subresource Integrity (SRI) Specification (https://www.w3.org/TR/sri/)
- MDN Web Docs: Subresource Integrity (SRI) Usage and CORS Requirements (https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Subresource_Integrity)
