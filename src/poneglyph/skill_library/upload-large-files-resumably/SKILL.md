---
name: upload-large-files-resumably
description: "Use this when users upload large files (hundreds of MB to GB) over unreliable networks. Covers S3 multipart uploads with presigned part URLs, the tus protocol, chunk sizes and part limits, completing and aborting uploads, lifecycle rules for incomplete parts, and checksum verification."
metadata:
  version: "1.0.1"
  tags: "resumable-upload, multipart-upload, s3-multipart, tus, large-files, chunked-upload"
  example-task: "Video uploads of 5 GB fail on flaky connections and restart from zero. Implement resumable uploads directly to S3."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Upload large files resumably

## Decision table

| Situation | Do |
| --- | --- |
| S3 target | CreateMultipartUpload server side, presign UploadPart URLs, client uploads parts in parallel, server CompleteMultipartUpload with ETags |
| Own server or many backends | tus protocol (tusd server, Uppy/tus-js-client) |
| Resume after reload | store uploadId and done parts; ListParts to recover |
| Abandoned uploads | bucket lifecycle AbortIncompleteMultipartUpload after N days |

## Commands and code

```bash
# S3 limits: parts 5 MiB to 5 GiB (last part may be smaller), max 10,000 parts, object max 48.8 TiB
# part size for 50 GB file: >= 50GB/10000 = 5.0 MB -> choose 16 MiB
# replaces the whole lifecycle config: merge with get-bucket-lifecycle-configuration output first
aws s3api put-bucket-lifecycle-configuration --bucket b --lifecycle-configuration \
  '{"Rules":[{"ID":"abort-mpu","Status":"Enabled","Filter":{},"AbortIncompleteMultipartUpload":{"DaysAfterInitiation":2}}]}'
```

## Pitfalls

- The browser needs CORS ExposeHeaders: ETag on the bucket to read part ETags.
- Incomplete multipart parts are billed storage and invisible in normal listings.
- Validate final size and type server side after completion; presigned part URLs do not constrain content.
- Use per-part checksums (x-amz-checksum-*) to detect corruption instead of trusting multipart ETags as MD5.
