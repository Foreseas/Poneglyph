---
name: secure-s3-buckets-and-presigned-urls
description: "Use this when storing user files in S3 or compatible object storage and handing out upload or download links. Covers Block Public Access, presigned URL expiry and scope, constraining uploads with POST policies, content-type and disposition, key naming, and bucket policies that enforce TLS and encryption."
metadata:
  version: "1.0.0"
  tags: "s3, presigned-url, object-storage, bucket-policy, block-public-access, uploads, aws"
  example-task: "Users upload avatars directly to S3 via presigned PUT; attackers uploaded 2 GB HTML files that render on our bucket domain. Lock it down."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Secure s3 buckets and presigned urls

## Decision table

| Situation | Do |
| --- | --- |
| Direct browser uploads with limits | presigned POST with content-length-range and exact Content-Type conditions |
| Downloads of private files | presigned GET, short expiry (minutes), Content-Disposition attachment for untrusted types |
| Public assets | serve via CDN with origin access control; keep Block Public Access on at account level |
| Key names | server-generated keys (uuid); never user filenames as the key prefix path |

## Commands and code

```python
s3.generate_presigned_post(Bucket=b, Key=f'u/{uid}/{uuid4()}',
  Fields={'Content-Type': 'image/png'},
  Conditions=[{'Content-Type': 'image/png'}, ['content-length-range', 1, 5_000_000]],
  ExpiresIn=300)
# bucket policy: Deny if aws:SecureTransport is false
# aws s3api put-public-access-block --bucket b --public-access-block-configuration BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
```

## Pitfalls

- A presigned PUT cannot limit size; use presigned POST or validate after upload and delete.
- Presigned URLs are valid up to the lifetime of the signing credentials; URLs signed with STS/role credentials die when the session expires.
- Serving user HTML or SVG from your main domain is stored XSS; use a separate domain and force download.
- Object ownership: since April 2023 new buckets disable ACLs (BucketOwnerEnforced); do not design around object ACLs.
