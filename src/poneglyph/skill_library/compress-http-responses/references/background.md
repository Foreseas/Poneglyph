# Compress HTTP responses: result format and failure cases

## Result format

Probe `br`, `gzip`, `identity`, `br;q=0, gzip` and `*;q=0`. Expect br, gzip, no coding, gzip and 406 respectively. Compare decoded hashes with `curl --compressed` on a supporting build. Repeat in reverse order through a warm cache.

## Failure cases

- If decoding fails, compare origin and edge headers and bytes for double encoding or a stale length. Correct the cache key and invalidate affected variants.
- If CPU or first-byte time spikes, precompress at build time, lower the quality setting or raise the measured minimum size. Keep sensitive routes excluded.

## Sources

- [RFC 9110 sections 8.4, 8.8.3.3, 12.5.3 and 12.5.5](https://www.rfc-editor.org/rfc/rfc9110.html)
- [RFC 9111 cache selection](https://www.rfc-editor.org/rfc/rfc9111.html)
- [RFC 7457 section 2.6 compression attacks](https://www.rfc-editor.org/rfc/rfc7457.html)
- [Node.js zlib and Brotli](https://nodejs.org/api/zlib.html)
- [Node.js HTTP headers](https://nodejs.org/api/http.html)
