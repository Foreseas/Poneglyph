# Serve HTTP byte range requests: result format and failure cases

## Result format

For a 1000-byte fixture use `curl -sS -D headers -o part -H 'Range: bytes=0-0' "$url"`. Expect 206, `bytes 0-0/1000` and one matching byte. Check `990-1200` and `-10` yield bytes 990–999, `1000-` yields 416 and `bytes */1000`, and a stale If-Range yields 200.

## Failure cases

- If playback stops early, compare actual bytes to the declared length and check proxy transformations. On short reads abort the stream and log the object version. Never append data from a replacement file.
- If range support disappears through a cache, compare the same conditional GET directly and at the edge, including Vary and Content-Encoding.
