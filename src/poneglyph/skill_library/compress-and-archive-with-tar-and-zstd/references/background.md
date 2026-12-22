# Compress and archive with tar and zstd: background

## Notes
zstd is typically much faster than xz at similar ratios at mid levels.

## Result format
Command used, size before/after, time, checksum.

## Failure cases
- Old tar without -I: pipe: tar -cf - proj | zstd -T0 > proj.tar.zst.
- "Unexpected end of file": truncated transfer; compare checksum.

## Sources (checked 2026-12-21)
- GNU tar manual (gnu.org/software/tar/manual)
- RFC 8878, Zstandard compression (rfc-editor.org)
