# Path traversal tables

## Lab probes (Python 3.13.5)

The author's own script, not part of this library: **20/20 passed**.

| # | Probe | Mechanism under test | Result |
| --- | --- | --- | --- |
| 1 | `join(base, "../secret.txt")` | naive join | **escapes** to sibling secret |
| 2 | `join(base, "/etc/passwd")` | absolute resets base | returns `/etc/passwd` |
| 3 | strip `../` once on `....//secret.txt` | incomplete neutralization | **still escapes** |
| 4 | `"/srv/data_evil".startswith("/srv/data")` | string prefix | **false positive** allow |
| 5 | `commonpath(base, sibling_evil)` | path-aware contain | **rejects** sibling |
| 6 | jail + `ok.txt` | realpath + commonpath | **accepts** |
| 7 | jail + `../secret.txt` | same | **rejects** |
| 8 | jail + `/etc/passwd` | absolute after join | **rejects** |
| 9 | `is_relative_to` + `subdir/nested.txt` | pathlib jail | **accepts** |
| 10 | `is_relative_to` + `../../secret` | pathlib jail | **rejects** |
| 11 | opaque ID `readme` → `ok.txt` | Access Reference Map | **hit** |
| 12 | opaque ID key `../secret.txt` | map miss | **None** |
| 13 | `..\\..\\windows\\win.ini` | Windows-ish string sim | **flagged** |
| 14 | `ok.txt` | same | not flagged |
| 15 | naive `dest / ../../evil.txt` | Zip Slip shape | **escapes** |
| 16 | resolve + `is_relative_to` on entry | Zip Slip fix | **rejects** |
| 17 | safe jail + `inner/a.txt` | Zip Slip fix | **accepts** |
| 18 | zip entry name `../../zip_evil.txt` | crafted archive | name is traversal |
| 19 | symlink `jail/link_out` → secret | resolve follows link | leaves jail |
| 20 | jail on `link_out` | realpath + commonpath | **rejects** |

## Control sketch

| Situation | Prefer | Avoid |
| --- | --- | --- |
| Download / static file by name | Opaque ID or allowlisted basename; resolve + `commonpath` / `is_relative_to` | `open(join(BASE, request.args["file"]))` |
| Templates / locales / themes | Enum / ID → path map | User string in `render_template(user + ".html")` |
| Cross-platform paths | Reject `\`, drive, UNC, ADS, trailing dot | Only ban `../` on `/`-split segments |
| Containment check | `commonpath` / `is_relative_to` / `Path.startsWith` (NIO) | `startswith(base)`, `commonprefix` |
| Sanitization | Allowlist charset + canonicalize once | Strip `../`, regex denylist only |
| Archives | `handle-untrusted-uploads-and-archives` extractor | Hand-rolled `for entry in zip: open(dest/entry)` |
| Symlinks in jail | `O_NOFOLLOW` / refuse links / re-check after resolve | Segment check without resolve |

## Bypass catalog (test these)

| Bypass | Why it works |
| --- | --- |
| `../../../etc/passwd` | Relative traversal (CWE-23) |
| `/etc/passwd` | Absolute; `join` discards base (CWE-36) |
| `....//` after strip `../` | Nested sequence reconstitutes `../` |
| `%2e%2e%2f` / `%252e%252e%252f` | Encoding before validation |
| `/var/www/images/../../../etc/passwd` | "Must start with base" without resolve |
| `../../../etc/passwd%00.png` | Null-byte extension (legacy stacks) |
| `..\\..\\windows\\win.ini` | Windows separators |
| `/srv/data_backup/...` vs base `/srv/data` | `startswith` sibling |
| Symlink inside base → outside | Resolve follows link |
| Zip entry `../../evil` | Zip Slip |

## Primary sources

- CWE-22 — https://cwe.mitre.org/data/definitions/22.html
- OWASP Path Traversal — https://owasp.org/www-community/attacks/Path_Traversal
- OWASP WSTG Directory Traversal File Include —
  https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/05-Authorization_Testing/01-Testing_Directory_Traversal_File_Include
- PortSwigger: File path traversal — https://portswigger.net/web-security/file-path-traversal
- CISA Secure by Design Alert (directory traversal, 2024-05-02) —
  https://www.cisa.gov/resources-tools/resources/secure-design-alert-eliminating-directory-traversal-vulnerabilities-software
- Snyk Zip Slip — https://security.snyk.io/research/zip-slip-vulnerability/
- Python os.path — https://docs.python.org/3/library/os.path.html (`commonpath`, `realpath`; prefer over `commonprefix`)

## Sibling boundaries

| Concern | Skill |
| --- | --- |
| General pathname jail (download, template, log path) | **this skill** |
| Upload storage names, zip/tar extract, bombs, serving origin | `handle-untrusted-uploads-and-archives` |
| Which object/row the caller may read | `enforce-object-level-authorization` |
| Server fetch of attacker URL | `prevent-server-side-request-forgery` |
| Crash-safe replace/rename of files you already control | `write-crash-safe-files` |
