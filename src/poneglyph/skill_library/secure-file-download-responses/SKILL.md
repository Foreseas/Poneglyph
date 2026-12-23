---
name: secure-file-download-responses
description: "Use this when an endpoint returns files (user uploads, exports, reports) to browsers. Covers Content-Disposition with RFC 6266/5987 filename encoding, header injection via filenames, nosniff and correct Content-Type, serving from a sandbox domain, range requests, and authorization per download."
metadata:
  version: "1.0.1"
  tags: "file-download, content-disposition, rfc6266, content-type, nosniff, sandbox-domain"
  example-task: "Downloads use Content-Disposition: attachment; filename=\" + original_name + \"; names with quotes, umlauts and newlines break or inject headers. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Secure file download responses

## Decision table

| Situation | Do |
| --- | --- |
| Filename with non-ASCII | filename="ascii-fallback" plus filename*=UTF-8''percent-encoded |
| Untrusted content (HTML, SVG, PDF from users) | attachment, nosniff, and ideally a separate cookieless domain |
| Trusted inline preview (images) | inline with exact image Content-Type from your own detection, not the client's |
| Large files | support Range via the framework or offload to object storage presigned URLs |

## Commands and code

```python
from urllib.parse import quote
def disposition(name):
    safe = ''.join(c for c in name if c.isprintable() and c not in '"\\\r\n') or 'download'
    ascii_ = safe.encode('ascii', 'ignore').decode() or 'download'
    return f"attachment; filename=\"{ascii_}\"; filename*=UTF-8''{quote(safe, safe='')}"
# plus: X-Content-Type-Options: nosniff, Cache-Control: private, no-store
```

## Pitfalls

- Echoing the uploaded Content-Type lets attackers serve text/html from your origin.
- Authorize every download by object owner; sequential IDs in download URLs are IDOR targets.
- Some frameworks (send_file, FileResponse) already build filename*; do not double encode.
- Path parameters naming files need path-traversal checks (see path traversal skill).
