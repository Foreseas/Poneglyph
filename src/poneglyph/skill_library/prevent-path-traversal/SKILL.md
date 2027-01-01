---
name: prevent-path-traversal
description: "Stop untrusted path fragments from escaping a restricted directory (CWE-22 / directory traversal / LFI / path injection): never pass raw filenames into filesystem APIs; prefer opaque IDs mapped to server paths; if a relative name is required, decode once, join under a fixed base, canonicalize (realpath / Path.resolve), then contain with commonpath or is_relative_to — never string startswith (sibling /uploads_evil bypass) or strip-../ sanitizers (....// reconstitutes); reject absolute, drive, UNC, NUL, and mixed-separator forms; treat archive entry names as the same class and cross-link handle-untrusted-uploads-and-archives for zip-slip budgets/links; prove with a Python lab (20/20) covering naive join escape, absolute join discard, strip-once bypass, startswith sibling false positive, commonpath/is_relative_to jail accept+reject, ID map, Windows-ish ..\\ detection, zip-slip naive vs safe, and symlink-out rejection."
metadata:
  version: "1.0.4"
  tags: "path-traversal, directory-traversal, cwe-22, cwe-23, cwe-36, lfi, local-file-inclusion, path-injection, dot-dot-slash, zip-slip, zipslip, file-path-traversal, pathname-limitation, realpath, commonpath, is-relative-to, path-resolve, path-jail, chroot-jail, opaque-id, access-reference-map, portswigger-path-traversal, owasp-path-traversal, cisa-directory-traversal, symlink-escape, alternate-data-streams, windows-traversal"
  requires: "code-reading, architecture-review, test-execution"
  example-task: "Our API serves /download?file= and templates via render(name) by joining under /var/app/data. A pen test read /etc/passwd with ../../../etc/passwd, bypassed a strip of '../', and a sibling path /var/app/data_backup passed startswith. Inventory every user-influenced path, replace with opaque IDs or resolve+contain jails, reject absolute/Windows forms, cover archive extraction via the uploads skill, and add regression probes."
  resources: "references/path-traversal-tables.md"
---

# Prevent Path Traversal

Use when designing, reviewing, or fixing any code that builds a filesystem
path from external input: download-by-name, static/image file routes,
template or locale file selection, log/report path parameters, include/
require of user-chosen modules, backup restore paths, plugin or theme
loaders, and hand-written archive extract loops. Also when a scanner,
bounty, or CISA KEV cites CWE-22 / directory traversal / LFI / Zip Slip,
or when `os.path.join`, `path.join`, `File`, `open`, `send_file`, or
`Path / user` appears next to request data. Inputs are every call site
that concatenates or joins user bytes into a path, the intended base
directory, whether the platform is POSIX or Windows, and whether archives
or symlinks are in scope. Produce an inventory of path construction sites,
an opaque-ID map or resolve-and-contain jail per site, rejection rules for
absolute/encoded/Windows forms, and automated probes that prove escapes
fail.

Archive extraction (zip-slip, tar links, bombs) is covered in depth by
`handle-untrusted-uploads-and-archives`. This skill owns the *general*
pathname-to-restricted-directory problem for non-upload opens and
cross-links that skill for the archive subset. Object *authorization*
(which file row Alice may read) is `enforce-object-level-authorization`;
SSRF when the "path" is a URL the server fetches is
`prevent-server-side-request-forgery`.

## Knowledge that changes decisions

- **CWE-22 is "pathname not limited to a restricted directory."** Relative
  traversal (`../`, CWE-23) and absolute traversal (`/etc/passwd`, CWE-36)
  are children of the same class. OWASP Path Traversal, OWASP WSTG
  Directory Traversal/File Include, PortSwigger Web Security Academy, and
  CISA's 2024 Secure by Design Alert (directory traversal still in KEV)
  are the primary catalogs. Lab: `join(base, "../secret.txt")` resolves
  to a sibling secret outside the jail.
- **Prefer not to put user bytes in paths at all.** CWE-22 and PortSwigger
  recommend an allowlist or opaque ID → server path map (Access Reference
  Map). The client sends `file_id=readme`; the server looks up
  `readme → ok.txt` under a fixed base. A traversal string is then just an
  unknown key. Lab: ID map hits `readme`, misses `../secret.txt`.
- **`os.path.join` / `path.join` are not jails.** On POSIX,
  `os.path.join("/srv/data", "/etc/passwd")` returns `/etc/passwd` (absolute
  second argument discards the base — CWE demonstrative example; lab case
  2). Node and Windows have the same absolute-reset behavior. Always treat
  join as "assemble candidates," never as "contain."
- **Canonicalize, then contain with path APIs — not string prefix.**
  Resolve with `realpath` / `Path.resolve()` (collapses `..` and follows
  symlinks), then require `os.path.commonpath([base, target]) == base` or
  `target.is_relative_to(base)` (Python 3.9+). Do **not** use
  `candidate.startswith(base)`: `/srv/data_evil/x` starts with `/srv/data`
  (lab: sibling `_evil` is a false positive; `commonpath` rejects it).
  Include the separator or use path-component APIs so `/storage-private`
  cannot match `/storage` (OWASP Symfony cheat-sheet pattern). Prefer
  `commonpath` over deprecated `commonprefix` (character-wise; Python docs
  warn it is unsafe for path prefixes).
- **Strip / denylist sanitizers reconstitute traversal.** Removing `../`
  once turns `....//` into `../` (PortSwigger nested sequences; CWE-182
  incomplete neutralization). Double URL encoding (`%252e%252e%252f`),
  overlong UTF-8 (`..%c0%af`), null-byte extension tricks, and
  "must start with base folder" checks that still allow
  `/var/www/images/../../../etc/passwd` are the classic bypass set. Decode
  and canonicalize *once* before validation (CWE-180); never validate then
  decode again (CWE-174).
- **Symlinks move the target after your string check.** A jail entry that
  is a symlink to `/etc/passwd` passes a naive `..`-segment denylist and
  fails only after `resolve()`. Lab: `link_out → secret` leaves the jail on
  resolve; `commonpath` after resolve returns `None`. If the attacker can
  plant links inside the base, refuse following links (`O_NOFOLLOW` /
  `lstat`) or re-check containment on the real path at open time.
- **Windows and mixed separators.** Both `../` and `..\` traverse on
  Windows (PortSwigger). A backslash is an ordinary character on POSIX, so
  a `..` segment check that only splits on `/` can accept `..\..\evil` that
  later becomes traversal on Windows or in a library that normalizes
  separators. Also watch drive letters, UNC (`\\host\share`), NTFS ADS
  (`file.txt:stream`), trailing dots/spaces, and reserved device names —
  detailed under `handle-untrusted-uploads-and-archives` for upload names;
  apply the same rejection when user input becomes any path component.
- **Zip Slip is path traversal per archive entry.** Snyk (2018): crafted
  entry names like `../../evil.sh` overwrite outside the extract directory.
  Lab: naive `dest / entry` escapes; resolve + `is_relative_to` rejects.
  For production extractors use the uploads skill (link refusal, streamed
  byte budgets, `tarfile` `filter="data"` on patched runtimes).
- Measured lab (Python 3.13.5, the author's own, files not included):
  **20/20** checks — naive join escape, absolute join discard, strip-once
  bypass, startswith sibling false positive + commonpath reject, jail
  accept/reject for relative and absolute, `is_relative_to` nested accept +
  escape reject, ID map hit/miss, Windows-ish `..\ ` detection, zip-slip
  naive/safe + zip entry name, symlink resolve escape + jail reject.

## Method

1. Inventory every site where request, header, form, filename, archive
   entry, config override, or job argument reaches `open`, `send_file`,
   `include`, `Path / x`, `join`, `extract`, or template/locale loaders.
   Note the intended base directory and OS.
2. Eliminate user path bytes where possible. Replace download/template
   names with opaque IDs or a strict allowlist of basenames; store the
   real relative path server-side.
3. When a relative name is unavoidable: (a) reject empty, `.`, `..`, NUL,
   control chars, absolute forms, drive/UNC, backslash on cross-platform
   apps, trailing dot/space, reserved device names; (b) join under the
   resolved base; (c) `realpath` / `Path.resolve()`; (d) require
   `commonpath == base` or `is_relative_to(base)`; (e) open the resolved
   path only.
4. Decode URL/Unicode once up front; do not strip `../` as a primary
   control; do not trust extension suffixes (null-byte class is historical
   but still appears in older stacks).
5. For archives, call the owned extractor from
   `handle-untrusted-uploads-and-archives` (per-entry jail, no links,
   streamed budgets) — do not invent a second join loop.
6. Least privilege: run readers with filesystem rights limited to the
   jail; keep secrets outside the web root (CWE-22 operational guidance;
   CISA Secure by Design).
7. Prove in CI: traversal payloads (`../`, absolute, `....//`, encoded
   forms, Windows `..\`, sibling prefix, symlink-out if creatable) must
   404/403 with nothing read or written outside the base; happy-path
   nested files still succeed.

Read [the tables](references/path-traversal-tables.md) for a control sketch and the
list of bypasses to test.

## Boundaries and failure modes

- `startswith(base)` / `commonprefix` containment; forgetting the
  trailing separator so `/storage` matches `/storage-private`.
- Strip-`../` or regex denylists as the only control; validate-then-decode.
- Trusting `join` alone; trusting `normpath` / `Clean` without a post-check
  against the base (Go `filepath.Clean` still needs a root check;
  `filepath.Rel` must not start with `..`).
- Checking segments before a later NFKC / separator normalization that
  reintroduces `../`.
- Following attacker-planted symlinks without re-checking the real path;
  TOCTOU between check and open when the tree is attacker-writable.
- Treating Zip Slip as "only an upload problem" while leaving
  download-by-name and template paths unjailed — or duplicating a weak
  extract loop instead of using the uploads skill.
- Out of scope: malware scanning, content moderation, SSRF URL fetches,
  and which *object* the caller may access (OLA).

Done when: no client string reaches a filesystem API except through an
opaque map or a resolve+contain jail; absolute/Windows/encoded bypasses
are rejected; archives go through the uploads extractor; and CI probes
show 20-class escapes fail while legitimate nested reads succeed.

## Sources

- CWE-22 Improper Limitation of a Pathname to a Restricted Directory
  (children CWE-23, CWE-36) — https://cwe.mitre.org/data/definitions/22.html
- OWASP: Path Traversal attack — https://owasp.org/www-community/attacks/Path_Traversal
- OWASP WSTG: Testing Directory Traversal File Include —
  https://owasp.org/www-project-web-security-testing-guide/stable/4-Web_Application_Security_Testing/05-Authorization_Testing/01-Testing_Directory_Traversal_File_Include
- PortSwigger Web Security Academy: Path traversal —
  https://portswigger.net/web-security/file-path-traversal
- CISA / FBI Secure by Design Alert: Eliminating Directory Traversal
  Vulnerabilities in Software (2024-05-02) —
  https://www.cisa.gov/resources-tools/resources/secure-design-alert-eliminating-directory-traversal-vulnerabilities-software
- Snyk: Zip Slip Vulnerability (2018) —
  https://security.snyk.io/research/zip-slip-vulnerability/
- Python `os.path.commonpath` / `realpath` docs; `pathlib.Path.resolve` /
  `is_relative_to` — https://docs.python.org/3/library/os.path.html
- Local measurements, October 2026: the author's Python 3.13.5 lab
  (20/20, files not included); details in references.
