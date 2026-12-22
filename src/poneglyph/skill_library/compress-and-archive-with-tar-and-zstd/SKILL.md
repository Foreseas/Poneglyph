---
name: compress-and-archive-with-tar-and-zstd
description: "use this when you need to create, list, verify and extract archives on Linux/macOS with tar and zstd (or gzip/xz), choose compression levels, exclude folders and extract untrusted archives safely. Not for backup strategy or retention design."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "tar, zstd, compression, archiving, cli"
  example-task: "Archive a 20 GB project directory quickly with zstd, exclude build caches and verify the result."
---
# Compress and archive with tar and zstd

## When to use / not
- Use for packaging and moving files.
- Not for backup rotation policies.

## Steps
1. Create with all cores: tar -I 'zstd -T0 -10' -cf proj.tar.zst --exclude=node_modules --exclude=.venv proj/.
2. Pick levels: zstd 1–3 for speed, 10–15 balanced, 19 (or `--ultra -22`, high RAM) for smallest; xz -9 only when size beats time.
3. Inspect ALL entries, symlinks and hardlinks before extracting: `tar -tvf proj.tar.zst` (do not truncate with `head`), checking for absolute paths, `../` traversal, unexpected symlinks/hardlinks or device nodes.
4. Extract unprivileged into an empty directory with resource/size limits (guarding against decompression bombs): `mkdir out && tar -xf proj.tar.zst -C out`.
5. Verify: zstd -t proj.tar.zst, and keep a sha256sum file beside the archive.
6. Preserve owners only when root extracts deliberately (--same-owner); otherwise files belong to the extractor.

## Pitfalls
- Extracting an unknown archive into home or /: path traversal or overwritten dotfiles.
- Compressing already compressed media: wastes CPU.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
