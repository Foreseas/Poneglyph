---
name: use-subresource-integrity-hashes-for-cdn-scripts
description: "use this when loading third-party JavaScript or CSS from a public CDN (`<script>` or `<link rel='stylesheet'>`) and wanting browsers to refuse executing tampered files using W3C Subresource Integrity (`integrity` + `crossorigin='anonymous'`). Not for dynamically changing unversioned scripts like analytics loaders."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, web, sri, cdn, frontend"
  example-task: "Generate a `sha384-...` SRI hash for a pinned CDN stylesheet and add `integrity` plus `crossorigin='anonymous'` to prevent supply-chain script tampering."
---
# Use Subresource Integrity hashes for CDN scripts

## When to use / not
- Use on EVERY static, version-pinned third-party script or stylesheet served from an external CDN or separate origin.
- Never apply SRI to floating/unversioned URLs (e.g., `/latest/widget.js` or Google Tag Manager) whose bytes change without notice—the browser will hard-block the file the moment the vendor updates it.

## Steps
1. **Pin exact immutable asset versions first (or self-host critical JS):** replace floating URLs (`@latest`, `@4`) with exact immutable versions (`@4.17.21/dist/lib.min.js`) so hashes stay valid indefinitely.
2. **Compute a Base64 digest (`sha256`, `sha384`, or `sha512`) locally from the verified file:** run `openssl dgst -sha384 -binary lib.min.js | openssl base64 -A` and prefix with `sha384-` (`sha256` is also valid per the W3C SRI spec; verify the file came from a trusted release first).
3. **Add `integrity` AND `crossorigin="anonymous"` (standard for credential-free public CDNs):** `<script src="https://cdn.example/lib@1.2.3.min.js" integrity="sha384-..." crossorigin="anonymous"></script>`—CORS is required for cross-origin bytes to be hash-checked.
4. **Verify CORS on the final GET response AND run a browser negative test:** test the final redirected GET (`curl -sSL -D - -o /dev/null -H 'Origin: https://yourapp.example' <cdn_url>`) for `Access-Control-Allow-Origin`, and verify in a browser that altering one character in `integrity` blocks execution.
5. **Automate hash generation in your build/CI pipeline and pair with CSP:** generate SRI hashes during asset builds (e.g., `webpack-subresource-integrity` / Vite SRI plugin) alongside a strict Content Security Policy (do NOT rely on obsolete `require-sri-for`).

## Pitfalls
- Adding `integrity="sha384-..."` to a cross-origin CDN script WITHOUT `crossorigin="anonymous"`—browsers refuse to verify opaque responses and block the script.
- Applying SRI to a CDN that dynamically re-minifies or serves browser-specific polyfills per `User-Agent`, breaking hash matches for some users.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
