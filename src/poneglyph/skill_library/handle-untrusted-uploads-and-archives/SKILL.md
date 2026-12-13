---
name: handle-untrusted-uploads-and-archives
description: "Accept, store, unpack, scan, convert and serve user uploads (avatars, documents, CSV or ZIP imports, bundles, backups) so a file name cannot write outside its directory, an archive cannot escape through '..', absolute paths or symlinks, a small file cannot expand into gigabytes, a parser bug cannot run code in the web process, and a stored file cannot run script for other users. Store under server-generated names, check path containment before any file or directory is created, extract with link-refusing routines and numeric entry, byte, ratio and time limits counted while streaming, scan for malware in quarantine, decide type by decoding and re-encoding, parse in a sandbox, serve from a separate origin as attachment with nosniff; prove it with a hostile-file corpus."
metadata:
  version: "1.0.2"
  tags: "file-upload, file-uploads, upload, uploads, user-uploads, untrusted-files, upload-security, secure-upload, multipart, multipart-form-data, avatar-upload, document-upload, import, csv-import, zip-import, bulk-import, archive, archives, archive-extraction, unzip, untar, extract-zip, extractall, zip-slip, zipslip, tar-slip, path-traversal, directory-traversal, dot-dot-slash, cwe-22, cwe-434, cwe-409, unrestricted-file-upload, arbitrary-file-write, symlink-attack, hardlink, tarfile, tarfile-filter, extraction-filter, pep-706, data-filter, zipfile, shutil-unpack-archive, node-tar, adm-zip, yauzl, cve-2007-4559, cve-2025-4517, cve-2025-4138, cve-2024-0450, zip-bomb, zipbomb, decompression-bomb, compression-bomb, overlapping-entries, 42-zip, gzip-bomb, decompression-limits, pillow, decompressionbomberror, max-image-pixels, image-bomb, pixel-flood, imagemagick, imagetragick, libwebp, cve-2023-4863, re-encode, content-disarm, cdr, magic-bytes, file-signature, mime-sniffing, content-type, polyglot, gifar, svg-xss, stored-xss, html-upload, x-content-type-options, nosniff, content-disposition, attachment, sandbox-domain, user-content-domain, googleusercontent, csp-sandbox, htaccess, web-config, secure-filename, filename-sanitization, unicode-filename, nfkc, windows-reserved-names, alternate-data-streams, trailing-dot, unc-path, presigned-url, object-storage, quarantine, antivirus-scan, upload-size-limit"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our Flask app lets customers upload a profile picture, PDF invoices and a ZIP of product CSVs that we unpack into /srv/imports/<customer>. Files are saved under the original name in static/uploads and served from our main domain. A pen test overwrote a file via a ZIP entry, uploaded an SVG that ran script, and a 40 KB ZIP filled the disk. Redesign the upload, extraction, conversion and serving path and the tests."
  resources: "references/upload-tables.md, references/background.md"
  status: "verified"
  verified-by: "OWASP File Upload Cheat Sheet (antivirus or sandbox, decompressed-size limits) read 2026-12-12; earlier local measurements in the tables file; blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "ClamAV and scanner behaviour on archives; O_NOFOLLOW semantics on Windows; limit values are starting points, not tuned"
---
# Handle untrusted uploads and archives

Use when bytes chosen by someone else become a file on your disk or object store, or get parsed by your code: profile pictures, documents, CSV/Excel/ZIP imports, plugin or model bundles, backup restore, mail attachments, files fetched from user URLs; also for a pen test report of zip slip, traversal, stored XSS through an upload, a decompression bomb or an image-library CVE. Inputs: accepted formats and why, storage (disk, share, S3/GCS/Azure), parsing libraries and versions, who downloads the files and from which origin, the platform (Linux, Windows). Output: storage naming rule, extraction routine with budgets, type decision per format, parsing isolation, serving headers and origin, hostile-file test corpus.

## Decision rules

- Three victims, three controls: the filesystem (the name), the server (parser cost and bugs), other users (the serving origin). A name check does not stop a bomb; a virus scan does not stop SVG script.
- The client name never becomes a path: store under `<random-or-hash>.<derived-ext>`, keep the original as escaped, length-limited metadata. Sanitizers such as `secure_filename` are not allowlists.
- If an archive member name must become a path: reject empty, `.`, `..`, absolute, drive, UNC, backslash, colon, NUL, control characters, trailing dot or space, reserved device names, over-long parts, after every normalization (NFKC, separator conversion).
- Containment is checked BEFORE anything is created. Resolve the candidate path without I/O, require `is_relative_to(base)` on path components (never `startswith`), then make the parents inside a fresh directory and open with exclusive create and no symlink following. Opening or `mkdir` first and checking after has already written outside the base. Prefer streaming entries without writing files.
- Extraction is your own loop: refuse symlinks, hard links, devices and FIFOs, ignore stored modes, no recursive unpacking, reject duplicate names. With a library, tar needs `filter="data"` on the latest security release of a supported Python (older patch levels have tarfile filter bypasses) and still your own containment check; `zipfile` has no filters.
- Compression limits are numbers, counted on bytes actually written while streaming: entry count, bytes per entry, total bytes, wall time (CSV import start: 100 entries, 50 MB, 200 MB, 60 s). A per-entry ratio cap (for example 100:1) is an early reject, not the limit: bzip2/LZMA exceed DEFLATE's ratio and overlap bombs are many normal entries; treat library "possible zip bomb" warnings as errors.
- Images are archives of pixels: read dimensions from the header, reject above your own limit, turn `DecompressionBombWarning` into an error.
- Type is decided by decoding with a strict library and re-encoding, not by extension, `Content-Type` or magic bytes (a GIF/script polyglot passes). Rasterize or reject SVG.
- Quarantine, scan, promote: write to a quarantine location, run a malware scan (ClamAV or a scanning service) on the upload and on each extracted file, then promote. A scanner error or timeout rejects the file. The scan is one more signal; it does not replace decode, limits or serving rules.
- Parse in a worker with no network or secrets, memory/CPU/time limits, and only the accepted decoders enabled.
- Serve from a separate user-content origin, server-set `Content-Type`, `nosniff`, `attachment` unless a re-encoded image, `Content-Security-Policy: sandbox`; never in the web root; downloads need object-level authorization.
- CSV content: fixed encoding, row, column and field limits, schema validation, parameterized inserts, neutralize formulas (`=`, `+`, `-`, `@`) on export.

## Tests that must exist

- Name corpus: `../x`, `/x`, `C:x`, `\\host\s\x`, `..\x`, NUL, `‥/x`, `x.`, `CON`, 300-byte part, sibling `base_evil/x`; nothing outside base, and no directory or file created outside even transiently.
- Symlink/hard-link chain archive; duplicate names with different content; declared size smaller than real.
- Limit tests: 101 entries, 51 MB entry, total above 200 MB, ratio above the cap, DEFLATE/bzip2/LZMA bombs, an overlap bomb, nested ZIP; disk and memory stay bounded.
- EICAR as upload and inside a ZIP is rejected; scanner outage rejects.
- Pixel-flood image, GIF/JS polyglot, SVG with script, `.htaccess`; response headers on download.
- Run on every platform the code deploys on.

Done when no client value reaches a path except through the pre-creation containment check, archives extract through one owned routine with streamed budgets, every accepted file passes scan, decode and re-encode in an isolated worker, uploads are served from a separate origin, and the corpus passes in CI.

## Boundaries

Measurements, library behaviour, CVE history and failure modes: [background](references/background.md); path tables, expansion numbers, hostile corpus: [upload tables](references/upload-tables.md). SSRF for URL fetches, authorization of downloads and general code review are separate skills.
