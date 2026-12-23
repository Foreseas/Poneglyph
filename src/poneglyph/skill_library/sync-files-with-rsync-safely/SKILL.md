---
name: sync-files-with-rsync-safely
description: "Use this when copying or mirroring directories with rsync for backups or deploys. Covers the trailing slash rule, --delete dangers and --dry-run, archive mode and what it does not preserve, checksums vs mtime, partial transfers, excludes order, and ssh options."
metadata:
  version: "1.0.1"
  tags: "rsync, file-sync, backups, deploys, delete, dry-run, linux"
  example-task: "Our deploy script rsyncs build/ to the server with --delete; once it wiped the uploads folder. Make the sync safe."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Sync files with rsync safely

## Decision table

| Situation | Do |
| --- | --- |
| Copy contents of a dir | trailing slash on source (src/ dest/); without slash, the dir itself is created inside dest |
| Mirror with deletions | --delete only after --dry-run review, with excludes for data dirs (and --filter 'protect') |
| Preserve everything for backups | -aHAX --numeric-ids (hard links, ACLs, xattrs) |
| Large unreliable transfers | --partial --info=progress2, resume by rerunning |

## Commands and code

```bash
rsync -av --delete --dry-run --exclude 'uploads/' build/ deploy@web:/srv/app/ | less
rsync -av --delete --filter='protect uploads/' build/ deploy@web:/srv/app/   # protect blocks deletion only; same-named files are still overwritten
rsync -aHAX --numeric-ids --info=progress2 /data/ backup:/backups/data/
rsync -av -e 'ssh -p 2222' src/ host:dst/
```

## Pitfalls

- A missing or empty source directory with --delete deletes everything at the destination; check the source exists and is non-empty first. On I/O errors rsync skips deletions unless --ignore-errors.
- -a does not preserve hard links, ACLs or xattrs; add -H -A -X.
- Exclude patterns are relative to the transfer root; a leading / anchors them.
- Default change detection uses size and mtime; use -c (checksum) when mtimes are unreliable, at a CPU cost.
