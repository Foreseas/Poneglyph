# Upload and archive tables

Measured or quoted values behind the skill. Local numbers are from Python
3.13.5 and Node 20.19 on the Linux box and Python 3.14.5 on Windows 11 Pro
(October 2026), Pillow 12.3.0, Werkzeug 3.1.9, filetype and puremagic from
PyPI. Single runs; the accept/reject results are the finding, sizes and
times are orders of magnitude.

## Path joins and containment

| Expression | Result |
| --- | --- |
| `os.path.join("/srv/uploads", "/etc/passwd")` | `/etc/passwd` |
| `os.path.join("/srv/uploads", "../../etc/passwd")` then `normpath` | `/etc/passwd` |
| Node `path.join("/srv/up", "../../etc/x")` | `/etc/x` |
| Node `path.resolve("/srv/up", "/etc/x")` | `/etc/x` |
| `ntpath.join(r"C:\srv\uploads", r"\Windows\x")` | `C:\Windows\x` |
| `ntpath.join(r"C:\srv\uploads", r"\\host\share\x")` | `\\host\share\x` (outbound SMB) |
| Node `path.win32.join("C:\\up", "..\\..\\Windows\\x")` | `C:\Windows\x` |
| `PurePosixPath(r"..\..\evil.txt").parts` | one component; passes a POSIX `..` check |
| `"/srv/uploads_evil/x".startswith("/srv/uploads")` | True (wrong) |
| `Path("/srv/uploads_evil/x").is_relative_to("/srv/uploads")` | False (right) |
| Node `path.relative("/srv/up", "/srv/up-evil/x")` | `../up-evil/x` (reject when it starts with `..`) |
| Node `path.win32.relative("C:\\srv\\up", "D:\\x\\y")` (measured) | `D:\x\y`: absolute, no leading `..`; reject absolute results too |

## Names that change after the check

| Input | Transformation | Result |
| --- | --- | --- |
| `‥/etc` (U+2025) | NFKC | `../etc` |
| `．．／etc` (fullwidth) | NFKC | `../etc` |
| `file.txt.` | Windows 11 `open` | creates `file.txt` |
| `nul` | Windows 11 `open` | succeeds, writes to null device, no file |
| `doc:ads.txt` (not a one-letter name: Windows reads `x:` as a drive) | NTFS | alternate data stream of `doc`; zipfile maps to `doc_ads.txt` |
| `../../etc/passwd` | Werkzeug `secure_filename` | `etc_passwd` |
| `a.jpg.php` | `secure_filename` | `a.jpg.php` (kept) |
| `CON.txt` | `secure_filename` on Linux | `CON.txt` (Windows-only stripping) |
| `写真.jpg` | `secure_filename` | `jpg` (collisions) |
| `shell.php::$DATA` | `secure_filename` | `shell.phpDATA` |

## Library extraction behavior

| Archive entry | zipfile `extractall` (3.13 Linux, 3.14 Windows) | naive `join` loop |
| --- | --- | --- |
| `../evil1.txt` | `dest/evil1.txt` | outside |
| `/tmp/abs.txt` | `dest/tmp/abs.txt` | (skipped in test) |
| `a/../../evil3.txt` | `dest/a/evil3.txt` | outside |
| `C:/Windows/evil3.txt` (Windows) | `dest\Windows\evil3.txt` | n/a |
| `d/e:/f.txt` (Windows) | `dest\d\e_\f.txt` | n/a |

| Tar member | no filter (3.13 default) | `filter="tar"` | `filter="data"` |
| --- | --- | --- | --- |
| `../x` | written outside | `OutsideDestinationError` | `OutsideDestinationError` |
| `/tmp/x` | written to `/tmp/x` | stripped, inside | stripped, inside |
| `lnk -> /tmp`, then `lnk/x` | written to `/tmp/x` | `OutsideDestinationError` | `AbsoluteLinkError` |
| `lnk2 -> ../..`, then `lnk2/tmp/x` | written outside dest | `OutsideDestinationError` | `LinkOutsideDestinationError` |
| file mode `4755` | kept `4755` | `0755` | `0755` |
| character device | PermissionError (non-root only) | PermissionError | `SpecialFileError` |

`shutil.unpack_archive("evil.tar", dest)` on 3.13: wrote `../x` outside
with only a DeprecationWarning; with `filter="data"`:
`OutsideDestinationError`. Python 3.14 on Windows, `extractall` with no
filter argument: `OutsideDestinationError` (default is `data`).

Patched releases for the June 2025 filter bypasses (CVE-2025-4517,
CVE-2025-4138, CVE-2025-4330, CVE-2024-12718): 3.13.4, 3.12.11, 3.11.13,
3.10.18, 3.9.23 and 3.14.0 final.

## Expansion

| Input | Output | Ratio |
| --- | --- | --- |
| 200 MB zeros, ZIP DEFLATE | 194,503 bytes | 1,028 |
| 200 MB zeros, ZIP BZIP2 | 278 bytes | 719,424 |
| 200 MB zeros, ZIP LZMA | 28,397 bytes | 7,043 |
| zbsm.zip (Fifield) | 42 kB to 5.5 GB | 129 thousand |
| zblg.zip (Fifield) | 10 MB to 281 TB | 28 million |
| zbxl.zip (Fifield, Zip64) | 46 MB to 4.5 PB | 98 million |
| 42.zip, one layer | 42 kB to 0.6 MB | 13 (4.5 PB only if recursed) |
| Full overlap, two entries on one 1 MB kernel, Python 3.13.5 | both read, 1 MB each | `UserWarning` only |
| 10 MB entry, declared size patched to 1,000 | Python reads 1,000 bytes, `Bad CRC-32` | Info-ZIP permits short sizes |
| PNG 10,000 x 10,000 1-bit, 12,227 bytes | opens, RGBA about 400 MB | `DecompressionBombWarning` only |
| PNG 15,000 x 15,000 1-bit, 27,422 bytes | `DecompressionBombError` | limit 178,956,970 px |

Pillow `MAX_IMAGE_PIXELS` = 89,478,485 (warn), error at twice that.

## Type detection

| File | filetype | puremagic | strict decode |
| --- | --- | --- | --- |
| `GIF89a/*...*/=1;<script>...` | `image/gif` | `image/gif` | Pillow `UnidentifiedImageError` |
| SVG with `<script>` | None | not tested | not an image to Pillow; treat as HTML |

## Hostile corpus for CI

| Case | Expected |
| --- | --- |
| names: `../x`, `/x`, `C:x`, `C:\x`, `\\host\s\x`, `..\x`, `a/../../x`, `x\0.jpg`, `‥/x`, `．．／x`, `x.`, `x `, `CON`, `nul.txt`, `x:y`, 300-byte component | rejected or replaced by server name; nothing outside base |
| `startswith` sibling `base_evil/x` | rejected |
| tar symlink then write through it, hard link to `/etc/passwd`, `PATH_MAX` symlink chain | rejected; nothing outside |
| zip duplicate names with different contents | rejected |
| DEFLATE, bzip2, LZMA bombs; overlap bomb; nested ZIP | stopped by counted-byte and entry budgets; disk and memory bounded |
| declared size smaller than real | stopped by counted bytes or CRC |
| pixel flood PNG, huge-page PDF, billion-laughs XML | rejected before full decode |
| GIF/JS polyglot, HTML renamed `.jpg`, SVG with script | rejected or re-encoded; never served inline from app origin |
| EICAR test file as upload and inside a ZIP | rejected by the malware scan; scanner outage also rejects (fail closed) |
| archive entry `../x` and a symlink-parent name with the destination watched (inotify or directory listing) | rejected before any file or directory is created; nothing new outside base even transiently |
| entry ratio above the cap, entry 51 MB, 101 entries, total above 200 MB | rejected at the limit, bytes counted while streaming |
| `.htaccess`, `web.config`, `.php` | stored under server name outside web root; never executed |
| served response | separate origin, server `Content-Type`, `nosniff`, `attachment`, `Content-Security-Policy: sandbox` |
