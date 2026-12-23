# Prevent Zip Slip and decompression bombs when extracting archives: background

## Notes
Zip Slip (path traversal + symlink escape) and decompression bombs remain top real-world CVEs across web apps, CI runners, and package managers.

## Result format
A hardened streaming archive extractor blocking path traversal, symlinks, forged sizes, and decompression bombs.

## Failure cases
- A `.tar` archive creates a symlink `a -> /etc` in entry 1 and writes `a/passwd` in entry 2: rejecting ALL symlink/hardlink members completely defeats multi-entry symlink escapes.
- Nested archives (`.zip` inside `.zip`): disable recursive extraction or enforce a strict global byte budget and max recursion depth of 1.

## Sources (checked 2026-12-23)
- Snyk Security Research: Zip Slip Vulnerability Advisory & Remediation (https://security.snyk.io/research/zip-slip-vulnerability)
- Python Official Docs: tarfile Extraction Filters (PEP 706) (https://docs.python.org/3/library/tarfile.html#tarfile-extraction-filter)
