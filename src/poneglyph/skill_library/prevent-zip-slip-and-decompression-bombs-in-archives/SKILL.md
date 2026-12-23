---
name: prevent-zip-slip-and-decompression-bombs-in-archives
description: "use this when a backend service, CLI, or upload pipeline extracts untrusted `.zip`, `.tar.gz`, or `.tar` archives and needing to block path traversal (`../../etc/cron.d`), symlink escapes, and 1000:1 zip-bomb disk/memory exhaustion safely. Not for trusted local dev-machine archives."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "security, archives, zip, tar, path-traversal, backend"
  example-task: "Harden a Python/Node file-upload extractor so malicious `.zip`/`.tar.gz` files cannot write outside the target sandbox directory or exhaust disk space."
---
# Prevent Zip Slip and decompression bombs when extracting archives

## When to use / not
- Use on ANY code that unpacks user-uploaded, third-party, or webhook-delivered `.zip`, `.tar`, `.tgz`, or `.jar` archives.
- Not needed when merely hashing or storing an uploaded archive as an opaque blob without decompressing it.

## Steps
1. **Enforce component-safe, no-follow writes beneath a private root:** validate each archive path segment (no `..`, no absolute paths, no Windows drive prefixes), resolve canonical paths with real filesystem resolution (note Node `path.resolve` is lexical only—use `fs.realpathSync` + `O_NOFOLLOW` where supported), and assert every target stays strictly inside `canonical_dest_dir + os.sep`.
2. **Reject symlinks, hardlinks, device nodes, and absolute paths:** inspect every archive member header first; reject any entry that is a symlink/hardlink, starts with `/` or Windows drive letters (`C:`), or contains `..` segments.
3. **Enforce strict streaming decompression quotas (anti-zip-bomb):** NEVER trust the archive header's claimed `file_size` (attackers forge it). Stream-read each entry in small chunks (e.g. 64 KB) while counting **actual decompressed bytes** across the entire archive, aborting immediately if total bytes exceed your limit (e.g. 50-100 MB), entry count exceeds your cap (e.g. 1,000 files), or compression ratio looks extreme (>100:1).
4. **Never rely on built-in filters alone for full policy:** Python 3.12+ `tarfile.extractall(path, filter='data')` blocks path traversal and device nodes, **but does NOT enforce a strict no-links policy (in-tree symlinks/hardlinks are still allowed) or decompression byte/file quotas**—combine explicit member rejection of all links/special files with streaming byte-count caps.
5. **Extract into a fresh temporary directory with restrictive permissions** and clean up completely on any validation failure so partial malicious payloads never linger.

## Pitfalls
- Checking `if '..' in entry.name` only — misses absolute paths (`/etc/passwd`), Windows backslashes, and two-step symlink attacks inside `.tar` archives.
- Checking `zipinfo.file_size < MAX_BYTES` without counting actual streamed bytes — forged ZIP headers bypass header-only checks completely.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
