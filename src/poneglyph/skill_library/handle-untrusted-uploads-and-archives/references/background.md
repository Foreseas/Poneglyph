# Background, measurements and failure modes

Use when building, reviewing or fixing any path where bytes chosen by
someone else become a file on your disk or object store, or get parsed by
your code: profile pictures, document uploads, CSV/Excel/ZIP imports,
plugin, theme, model or skill bundles, backup restore, CI artifacts, mail
attachments, files fetched from user URLs. Also when a pen test reports zip
slip, path traversal, stored XSS through an uploaded file, a decompression
bomb or an image-library CVE. Inputs are the accepted formats and why each
is needed, where files are stored (local disk, network share, S3/GCS/Azure
blob), which code parses them (image, PDF, Office, archive, CSV libraries
and versions), who downloads them later and from which origin, and the
platform (Linux, Windows, macOS paths behave differently). Produce the
storage naming rule, the extraction routine with its budgets, the type
decision per format, the parsing isolation, the serving headers and origin,
and a hostile-file test corpus.

## Knowledge that changes decisions

An upload has three separate victims, and each needs its own control: the
filesystem (the name decides where bytes land), the server (the parser
decides how much memory, disk and CPU the bytes cost, and parser bugs run
code), and other users (the serving path decides whether the bytes run as
script in your origin). A control at one layer does nothing for the others:
a perfect file name check does not stop a bomb, and a virus scan does not
stop SVG script.

### The client file name is a path expression

Path joins do not contain anything. Measured (Python 3.13, Node 20):
`os.path.join("/srv/uploads", "/etc/passwd")` returns `/etc/passwd`;
Node `path.join("/srv/up", "../../etc/x")` normalizes to `/etc/x`; on
Windows `ntpath.join(r"C:\srv\uploads", r"\Windows\x")` gives
`C:\Windows\x` and a UNC name gives `\\host\share\x` (an outbound SMB
connection that can leak NTLM credentials). The common containment check
`resolved.startswith(base)` is wrong: `/srv/uploads_evil/x` starts with
`/srv/uploads` (measured True in both Python and Node); compare path
components (`Path.is_relative_to`, `os.path.commonpath`, Node
`path.relative` not starting with `..`; on Windows `path.win32.relative("C:\\srv\\up", "D:\\x")` returns the absolute `D:\x`, so also reject absolute results).

Platforms disagree about what a separator is. On POSIX a backslash is an
ordinary character, so `..\..\evil.txt` is one harmless-looking component
that passes a `..` segment check, then becomes traversal when the same
name reaches Windows or a library that converts separators. Windows also
rewrites names after your check: measured on Windows 11, `open("file.txt.")`
created `file.txt` (trailing dot dropped, so a blocked extension can come
back), `open("nul")` succeeded and wrote to the null device with no file, and
`x:ads.txt` addresses an NTFS alternate data stream. Unicode normalization
can manufacture separators: NFKC turns `‥` (U+2025) and fullwidth `．．／`
into `../` (measured), so a check before normalization passes and a later
NFKC step (framework, filesystem, search index) creates traversal.

Sanitizers are not allowlists. Werkzeug 3.1.9 `secure_filename` turned
`../../etc/passwd` into `etc_passwd` but kept `a.jpg.php`, kept `CON.txt` on
Linux (reserved-name stripping only runs on Windows), and reduced
`写真.jpg` to `jpg`, so two users' Japanese file names collide. The robust
rule is that the client name never becomes a path: the server generates
the stored name (random id or content hash plus the extension the server
derived from the verified type), and the original name is kept as metadata,
length-limited and escaped when displayed (OWASP File Upload Cheat Sheet).

### Archive entries are many file names plus links

Zip slip is the same bug repeated per entry: a hand-written loop that joins
`entry.name` to the destination. Snyk's 2018 disclosure found it in
thousands of projects across Java, JavaScript, .NET, Go and Ruby. Measured,
Python's `ZipFile.extractall` sanitizes: `../evil1.txt`, `/tmp/abs.txt` and
`a/../../evil3.txt` all landed inside the destination on Linux 3.13 and
Windows 3.14 (it drops `..`, strips drive letters, replaces `:` with `_`).
The naive loop over the same archive wrote two files outside. Most bugs are
in your own loop, not the library.

Tar adds symlinks, hard links, devices and permission bits. Python's
`tarfile` traversal (CVE-2007-4559) stayed open for 15 years; Trellix
estimated in 2022 that over 350,000 open-source projects used the
vulnerable pattern. PEP 706 added extraction filters in 3.12 (backported to
security releases); the default became `"data"` only in 3.14. Measured on
3.13.5 with no filter (default, only a DeprecationWarning): `../x`, an
absolute `/tmp/x` and a two-step symlink (entry 1 `lnk -> /tmp`, entry 2
`lnk/x`) all wrote outside the destination, and a setuid bit `4755`
survived. `shutil.unpack_archive` on a tar did the same. With
`filter="data"` all were refused (`OutsideDestinationError`,
`AbsoluteLinkError`, `LinkOutsideDestinationError`, `SpecialFileError`) and
setuid was stripped; on Windows Python 3.14 the default refused `../x`. The
filters themselves were bypassed in June 2025 (CVE-2025-4517 critical
arbitrary write via a symlink chain that exceeds `PATH_MAX` during
`realpath`, CVE-2025-4138, CVE-2025-4330, CVE-2024-12718); fixed releases
normalize link targets and re-check on link fallback. node-tar had the same
class (CVE-2021-32803 symlink cache, CVE-2021-32804 absolute paths). The
mechanism to remember: a per-entry name check cannot see that an earlier
entry turned a directory into a link, so containment must be checked on
the real path at write time, or links must be refused outright. Most
imports need no links, devices or modes at all; refusing every non-regular
entry is simpler than checking them.

### Small inputs expand without bound

DEFLATE alone cannot exceed about 1032:1 (measured 1026 to 1028 on zeros),
so a per-entry ratio check feels sufficient, but formats differ: the same
zeros reached 719,424:1 as bzip2 inside a ZIP and 7,043:1 as LZMA
(measured), and Fifield (WOOT 2019) overlaps many entries on one compressed
kernel for quadratic growth: 42 kB to 5.5 GB, 10 MB to 281 TB, 46 MB to 4.5
PB with Zip64, all in one non-recursive pass. 42.zip needs recursive
unpacking; Fifield's bombs do not. Python 3.12.2+ flags overlapped entries
(CVE-2024-0450), but measured on 3.13.5 a fully overlapped archive only
raised a `UserWarning` ("possible zip bomb") and both entries read
successfully. Two entries with the same name also listed twice while
`read(name)` returned only one, so a scanner that iterates names and an
extractor that iterates entries can see different files.

Declared sizes in headers are claims. Python stopped at the declared 1,000
bytes of a 10 MB entry and failed on CRC (measured), but Fifield's
compatibility table shows Info-ZIP UnZip accepts too-short declared sizes.
Summing `file_size` before extraction is a cheap early reject, never the
limit; the limit is bytes actually written, counted while streaming, with
an entry-count cap, a total-output cap, no recursive unpacking, and a wall
clock deadline. Fifield's conclusion is the design rule: do not enumerate
bomb types, put external limits on time, memory and disk around the parser.

Images are archives of pixels. Pillow 12.3 `MAX_IMAGE_PIXELS` is
89,478,485; between that and twice that it only warns. Measured: a 12 KB
PNG of 10,000 x 10,000 opened with only `DecompressionBombWarning` and its
RGBA conversion allocated about 400 MB; a 27 KB 15,000 x 15,000 PNG raised
`DecompressionBombError`. Read dimensions from the header and reject above
your own product limit (an avatar needs no 100 megapixels), and turn the
warning into an error. The same applies to PDF (stacked FlateDecode
streams), XML (entity expansion) and spreadsheet imports (row and cell
counts).

### Parsers are the attack surface

Image and document libraries have a long record of code execution from a
crafted file: ImageTragick (CVE-2016-3714, ImageMagick delegates run shell
commands from an image), libwebp CVE-2023-4863 (heap overflow exploited in
the wild, reachable from any app that decodes WebP). Content checks do not
prevent this, because the check itself runs the parser. Decode untrusted
files in a separate process with no network, no secrets, a read-only
filesystem except a scratch directory, and memory, CPU and time limits;
restrict decoders to the formats you accept (ImageMagick `policy.xml`,
Pillow's `formats=` argument to `Image.open`); keep these libraries on a
fast patch track.

### Type is decided by decoding, not by labels

Extension and `Content-Type` are client claims; magic bytes are a slightly
harder claim. Measured: a file starting `GIF89a` followed by
`<script>...` was classified `image/gif` by both `filetype` and `puremagic`,
while Pillow refused to decode it. A polyglot passes signature checks by
construction. The strong type test is to decode with the strict library for
the expected format and write a new file from the decoded content
(re-encode images, re-render or CDR documents), keeping only what the
product needs and dropping metadata; reject what does not decode. SVG is an
XML document that can carry script and was not detected at all by
`filetype` (returned None); treat it like HTML: rasterize it, sanitize
with an allowlist sanitizer, or only ever serve it as a download.

### Serving decides whether a file attacks other users

A stored file served inline from the application origin runs with that
origin's cookies and DOM: uploaded HTML, SVG, and anything a browser can be
persuaded to sniff as HTML is stored XSS. Google moved user content to
separate sandbox domains for this reason (Zalewski, "Content hosting for
the modern web", 2012). Serve user files from a different registrable
domain without app cookies, with a server-chosen `Content-Type` from the
verified type, `X-Content-Type-Options: nosniff`, `Content-Disposition:
attachment` for anything that is not a re-encoded image, and
`Content-Security-Policy: sandbox` on user-content responses. Never place
uploads where the web server executes or configures by directory
(`.htaccess`, `web.config`, `.php`): store outside the web root or in object
storage. Who may fetch a stored file is an object-level authorization
question (see enforce-object-level-authorization).

## Method

1. Inventory every intake: forms, APIs, presigned-URL uploads, imports,
   URL fetches, email, restore. For each, write the allowed formats with a
   business reason, maximum bytes, maximum decoded dimensions or rows, and
   who will download the result. Formats without a reason are removed.
2. Bound bytes before parsing: reverse-proxy and framework body limits,
   streaming write with a counter (not `request.files[...].read()` into
   memory), per-user quota. For presigned object-store uploads enforce size
   and type in the signed policy where the store supports it (for example S3
   POST policy `content-length-range`) and re-verify after upload, because
   the client otherwise chooses both.
3. Store under a server name: `<random-or-hash>.<derived-ext>` in a
   quarantine prefix, original name only in the database. If a user-chosen
   path is unavoidable (archive member layout), validate after every
   normalization the system applies: reject empty, `.`, `..`, absolute,
   drive or UNC forms, backslash, colon, NUL, control characters, trailing
   dot or space, reserved device names, and over-long components; then join,
   resolve, and require `is_relative_to(base)` on the resolved path.
   Order matters: this check runs BEFORE anything is created. Opening with
   exclusive create, `mkdir -p` of the parents or writing the first byte
   already puts a file or directory outside the base if the name was bad, and
   a check after creation can only report the damage. Resolve the candidate
   without touching the disk, check containment, create the parents inside
   a fresh directory you made, then open with exclusive create and no
   following of a final symlink (`O_CREAT | O_EXCL | O_NOFOLLOW`; `O_NOFOLLOW` covers only the last path component, so walk the parents with directory file descriptors or `openat`); re-resolve the
   parent directory and re-check it just before the open if links are
   possible. Streaming entries without writing them avoids the problem.
4. Extract archives with a routine you own: iterate entries, refuse every
   non-regular entry (symlink, hard link, device, FIFO) unless the product
   truly needs links, apply the step 3 name check, open the target with
   exclusive create into a fresh empty directory, copy in chunks while
   counting actual bytes against per-entry and total budgets, cap entry
   count and wall time, never recurse into nested archives automatically,
   and ignore stored modes and owners. Write the limits down as numbers.
   Starting values for a CSV import: at most 100 entries, 50 MB per entry,
   200 MB in total, 60 s wall time, stored or DEFLATE only. A per-entry
   compression-ratio cap (for example 100:1, declared size over compressed
   size, rechecked as a running ratio while streaming) is a cheap early
   reject, never the only limit: overlap bombs are many entries of normal
   ratio, and the counted bytes, entry count and deadline stop them. Where you use the library, require
   `filter="data"` on the latest security release of a supported Python branch (the 3.13.4-era minimums miss later tarfile filter bypasses, CVE-2026-19672 and CVE-2026-82049, and zipfile memory exhaustion, CVE-2026-15310, all fixed in 3.13.16) and make warnings about overlapped entries fatal. The data filter strips leading slashes from member names instead of rejecting them, so keep your own containment check.
   Run it in the sandbox from step 6.
5. Decide type by decoding: for each accepted format, check the header
   (dimensions, page count, row count) against limits, decode with a strict
   library restricted to that format, re-encode to the canonical output
   format, and derive the stored extension and `Content-Type` from what was
   produced. Rasterize or reject SVG; treat HTML, XML and Office macro
   formats as active content.
6. Isolate parsing: run decode, convert, extract and scan in a worker
   process or container with no credentials, no network, a scratch
   directory, memory and CPU limits and a deadline; the web process only
   moves bytes. Scan the upload (and each extracted file) for malware in
   quarantine before promotion (ClamAV or a scanning service, OWASP File
   Upload Cheat Sheet: "antivirus or a sandbox"); a scanner error or timeout
   rejects the file, it does not wave it through. The scan is an additional
   signal, not the type decision, and does not stop SVG script or bombs.
7. Promote and serve: move the processed file from quarantine to the
   served store only after steps 4 to 6 pass; serve from a separate
   user-content domain with `nosniff`, server-set `Content-Type`,
   `attachment` by default, `CSP: sandbox`, and object-level authorization
   on the fetch. Short-lived signed URLs are fine for delivery.
8. Test with a hostile corpus in CI (see references): traversal names in
   every spelling, Windows forms, Unicode forms, symlink and hard-link
   chains, duplicate names, a bomb per compression method and an overlap
   bomb, a declared-size lie, a pixel-flood image, a polyglot, an SVG with
   script, an `.htaccess`. Each must be rejected or neutralized, with disk
   and memory bounded and nothing written outside the destination.

## Boundaries and failure modes

- Checking the name, then joining with a library that keeps absolute
  paths, or containment by string prefix.
- Validating before a later normalization (NFKC, separator conversion,
  Windows trailing-dot stripping) that reintroduces traversal.
- Per-entry archive checks without considering that an earlier entry made
  a symlink or hard link; trusting a library filter on an unpatched runtime;
  relying on Python 3.12/3.13's unfiltered default or on
  `shutil.unpack_archive` without `filter`.
- Limiting archives by declared sizes or a fixed ratio; recursive unpacking;
  only per-entry limits (overlap bombs are many entries of normal size);
  treating a library warning as a block.
- Pillow's default as the image limit; decoding before checking dimensions.
- Trusting extension, `Content-Type` or magic bytes for the type; keeping
  the original bytes after a successful decode instead of the re-encoded
  output.
- Parsing in the web process with production credentials and network.
- Serving uploads inline from the app origin, letting the browser sniff,
  storing in the web root, or serving SVG as `image/svg+xml` inline.
- Mistaking a sanitizer such as `secure_filename` for an allowlist, or
  letting two users' names collide.
- Out of scope: malware analysis, DRM, content moderation and legal
  takedown policy (needed but separate), SSRF when the "upload" is a URL
  the server fetches (see deliver-and-verify-webhooks for resolve-then-pin
  and egress rules), and general code review (review-code-for-security-flaws).

Done when: no client value reaches a path except through the validated,
resolved containment check; archives extract through one owned routine
with link refusal and streamed budgets; every accepted format is decoded,
re-encoded and limited before promotion, in an isolated worker; uploads are
served from a separate origin with `nosniff` and `attachment`; and the
hostile corpus passes in CI on every platform the code runs on.

## Sources

- OWASP File Upload Cheat Sheet (extension, content-type and signature
  limits, server-generated names, storage outside webroot, `.htaccess` and
  `web.config`, NTFS ADS and 8.3 names, re-encoding, decompressed-size
  limits); CWE-22, CWE-434, CWE-409.
- Snyk Security Research, "Zip Slip Vulnerability" (June 2018).
- Trellix Advanced Research Center on CVE-2007-4559 (2022, about 350,000
  affected projects); PEP 706 "Filter for tarfile.extractall"; Python
  `tarfile` extraction-filter documentation; Python security announcement
  and NVD for CVE-2025-4517, CVE-2025-4138, CVE-2025-4330, CVE-2024-12718;
  Google security-research advisory GHSA-hgqp-3mmf-7h8f (realpath
  `PATH_MAX` bypass); CPython commit 3612d8f (gh-135034).
- CVE-2024-0450 (CPython zipfile quoted-overlap detection, gh-109858);
  GitHub advisories for node-tar CVE-2021-32803 and CVE-2021-32804.
- David Fifield, "A better zip bomb", USENIX WOOT 2019 and
  bamsoftware.com/hacks/zipbomb (overlap construction, ratios, parser
  compatibility table, external-limits conclusion); CVE-2019-13232.
- Pillow documentation, `Image.MAX_IMAGE_PIXELS` and
  `DecompressionBombError`; ImageTragick (CVE-2016-3714); CVE-2023-4863
  (libwebp heap overflow).
- Michal Zalewski, "Content hosting for the modern web", Google Online
  Security Blog (2012); MDN on `X-Content-Type-Options`,
  `Content-Disposition` and CSP `sandbox`.
- Local measurements, October 2026: Python 3.13.5 and Node 20.19 on the
  Linux box, Python 3.14.5 on Windows 11 Pro; Pillow 12.3.0, Werkzeug
  3.1.9, filetype, puremagic (details and numbers in references).
- GitHub skill and code reviewed as comparison: NVIDIA SkillSpector
  `_safe_zip_target` (rejects backslash, drive, `:`, reserved names,
  trailing dot, depth and byte limits; streamed extraction) and issue #109
  (a proposed `zipfile.extractall(filter="data")` fix that would raise
  `TypeError`, since only `tarfile` has filters); devs-group skillbox ZIP
  checks (50 MB total, 500 entries, 100:1 per file, nested archives and
  symlinks rejected). Both are useful checklists; neither covers tar links
  and filter bypasses, Unicode or Windows name rewriting, overlap bombs,
  image pixel floods, polyglots or the serving origin.
