---
name: stream-large-http-responses
description: "Use this when an endpoint returns big exports, logs, AI token streams or files that should not be buffered in memory. Covers chunked transfer, streaming generators per framework, backpressure, proxy buffering (nginx X-Accel-Buffering), timeouts, client disconnect handling, and error reporting mid-stream."
metadata:
  version: "1.0.1"
  tags: "streaming, chunked-transfer, http-streaming, backpressure, nginx-buffering, ndjson, export"
  example-task: "Our CSV export builds a 2 GB string in memory and the pod gets OOM-killed. Stream it from the database to the client."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Stream large http responses

## Decision table

| Situation | Do |
| --- | --- |
| Rows from a database | server-side cursor / iterator, write each chunk, never fetchall |
| Record streams for programs | NDJSON (one JSON object per line), not one big JSON array |
| Behind nginx | X-Accel-Buffering: no or proxy_buffering off for that location |
| Client disconnects | stop the query (check disconnect / catch broken pipe, cancel the cursor) |

## Commands and code

```python
import csv, io
from fastapi.responses import StreamingResponse
async def rows():
    async with pool.acquire() as c:
        async with c.transaction():
            async for r in c.cursor('SELECT * FROM orders'):
                buf = io.StringIO(); csv.writer(buf).writerow(r.values()); yield buf.getvalue().encode()  # RFC 4180 quoting
return StreamingResponse(rows(), media_type='text/csv', headers={'X-Accel-Buffering': 'no'})
```

## Pitfalls

- Once headers and some body are sent you cannot change the status code; signal mid-stream errors in-band (trailing error line) and log them.
- Gzip middleware may buffer the whole response; check that compression streams.
- Load balancer idle timeouts kill slow streams; send data or heartbeats regularly.
- Server-side cursors need an open transaction (psycopg named cursors, asyncpg cursor).
