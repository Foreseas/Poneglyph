---
name: serve-http-range-requests
description: "use this when implementing media seeking or resumable downloads. Parse byte ranges, apply If-Range validators, stream an exact 206 body and return correct 416 metadata."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  resources: "references/background.md"
  tags: "http-range, partial-content, if-range, streaming, downloads"
  example-task: "Make a download endpoint resume correctly when the client has a partial file and the object might have changed."
---

# Serve HTTP byte range requests

## When to use

Use for authorized GET requests on a stable, seekable representation with known size. For an unbounded generated stream, omit range support and serve the full response.

## Prerequisites

Open and authorize one immutable object version. Derive size `N`, strong ETag, media type and optional Last-Modified from that same version. Example uses Python 3.11+ and a single-range policy.

## Decision table

| Situation | Action |
| --- | --- |
| Ordinary preconditions give 304 or 412 | Stop there. Evaluate Range only when the response would otherwise be 200. Ignore Range for HEAD. |
| No range, unsupported unit, invalid syntax or several ranges | This implementation returns a full 200 and omits Content-Range. |
| If-Range fails strong comparison | Ignore Range and return the full current 200, even for an out-of-bounds offset. |
| Valid satisfiable bytes | Return 206 with inclusive endpoints. Clamp the last byte to `N-1`. |
| No satisfiable interval | Return 416 with `Content-Range: bytes */N` using the actual size. |

## Steps / commands

1. Select the coding before computing offsets. Prefer a stable identity variant when acceptable. Compare an If-Range entity tag by exact strong match. For an HTTP-date require a strong date validator and exact Last-Modified equality. Treat a weak or stale validator as a mismatch.
2. Parse only after those checks. This policy ignores excessively long fields and ranges on an empty representation. The `None` result requests a full response.

```python
import re

def byte_span(value, n):
    if not value or len(value) > 128 or n == 0:
        return None
    m = re.fullmatch(r"bytes=([0-9]*)-([0-9]*)", value.strip(), re.I)
    if not m or not any(m.groups()):
        return None
    a, b = m.groups()
    if not a:
        if int(b) == 0:
            return 416, None, None
        return 206, max(0, n - int(b)), n - 1
    start, last = int(a), int(b) if b else n - 1
    if b and last < start:
        return None
    if start >= n:
        return 416, None, None
    return 206, start, min(last, n - 1)
```

3. Advertise `Accept-Ranges: bytes`. For 206 set `Content-Range: bytes start-end/N` and `Content-Length: end-start+1` with numbers substituted, preserving the selected ETag and applicable caching headers. Seek to start. Read and send at most the remaining count per chunk, closing on disconnect.
4. For 416 with an empty body set `Content-Length: 0`. For a full 200 send the full length. If implementing multiple satisfiable ranges, use `multipart/byteranges` with a boundary and per-part Content-Range. Limit range count and coalesce overlaps.

## Pitfalls

- Offsets are zero-based and inclusive. `bytes=-500` asks for the last 500 bytes. `bytes=500-` starts at byte 500. A reversed range is invalid.
- Compressing after slicing invalidates the offsets. Reusing the same strong ETag for different byte sequences lets clients splice incompatible data.

## Result format and failure cases

See [references/background.md](references/background.md).

## Sources

- [RFC 9110 sections 13.1.5 and 13.2, preconditions](https://www.rfc-editor.org/rfc/rfc9110.html#section-13.1.5)
- [RFC 9110 section 14, byte ranges](https://www.rfc-editor.org/rfc/rfc9110.html#section-14)
- [RFC 9110 section 15.3.7, 206](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.3.7)
- [RFC 9110 section 15.5.17, 416](https://www.rfc-editor.org/rfc/rfc9110.html#section-15.5.17)
- [RFC 9111 partial response caching](https://www.rfc-editor.org/rfc/rfc9111.html#section-3.3)
