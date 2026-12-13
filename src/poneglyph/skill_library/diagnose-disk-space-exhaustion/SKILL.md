---
name: diagnose-disk-space-exhaustion
description: "use this when a Linux write fails with ENOSPC or No space left on device. Reconcile df and du, check inode pressure, find deleted files held open and measure the journal before reclaiming space."
metadata:
  version: "1.0.0"
  status: "verified"
  verified-by: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "examples and code were not executed; only the key facts were re-read against the cited sources"
  tags: "disk-space-exhaustion, enospc, linux, inodes, lsof, journald"
  example-task: "Writes fail under /var even though the visible files look small. Find what is holding the space."
---

# Diagnose disk space exhaustion

## When to use

Start with the exact failing syscall, timestamp and path. Route `ENOSPC` from `inotify_add_watch` to watch-limit diagnostics. Treat `EDQUOT` as a quota error.

## Prerequisites

Use GNU coreutils, findmnt and lsof in the writer's mount namespace. Use elevated read access to see other users' trees and descriptors. Pick the nearest existing parent if creation failed.

## Decision table

| Situation | Action |
| --- | --- |
| `Avail` near zero, free inodes remain | Rank allocated blocks on the affected mount. |
| `IFree` near zero, plenty of bytes | Rank directories by number of inodes. Removing one huge file frees only one inode at most. |
| `df` high, `du` low | Check unlinked files, hidden mount contents, filesystem reservations and snapshots. |
| Journal is large | Verify which mount holds the journal and what retention permits. |

## Steps / commands

1. Set `p` to the affected path. Match the device to the process before doing an expensive scan.

```sh
findmnt -T "$p" -o TARGET,SOURCE,FSTYPE,OPTIONS
df -hP -- "$p"
df -iP -- "$p"
m=$(findmnt -n -o TARGET -T "$p") || exit 1
```

2. Check that `m` is the intended mount point. Run only the relevant scan, then repeat one level down inside the largest directory. Keep permission errors visible.

```sh
sudo du -x -B1 --max-depth=1 -- "$m" | sort -nr | head
sudo du -x --inodes --max-depth=1 -- "$m" | sort -nr | head
sudo lsof -nP +aL1 "$m"
sudo journalctl --disk-usage
```

3. For each large unlinked regular file, record device, inode, PID and numeric FD. Deduplicate by device and inode. Check actual allocation with `sudo stat -Lc '%b blocks of %B bytes' "/proc/$pid/fd/$fd"`.
4. Ask the owner to reopen logs or drain and restart the holder. Space returns after the last reference closes.
5. **Destructive, only for approved journal expiry.** With systemd 227+ and an example 500 MiB archive budget, run `sudo journalctl --rotate --vacuum-size=500M`. This deletes oldest archives across the selected journal.

## Pitfalls

- `du -x` skips other filesystems. Bind mounts on the same device can still distort totals. A sparse file's apparent size overstates allocation.
- Journal usage includes active files. Vacuum targets archived files, so the final total can exceed the requested size.

## Result format

Report path, mount, free bytes and inodes before and after, top directory or holding PID, and the intervention. Repeat the original operation safely as the service user and check growth after a normal interval.

## Failure cases

- If the mount is an overlay, inspect the writable upper layer on the host. For tmpfs check its own byte and inode limits.
- If root can write but the service cannot, check reserved blocks and user or project quotas. Avoid truncating a live database or deleting files behind its storage manager.

## Sources

- [GNU df options](https://man7.org/linux/man-pages/man1/df.1.html)
- [GNU du allocation and inode counts](https://man7.org/linux/man-pages/man1/du.1.html)
- [findmnt target lookup](https://man7.org/linux/man-pages/man8/findmnt.8.html)
- [lsof link-count selection](https://man7.org/linux/man-pages/man8/lsof.8.html)
- [journalctl rotation and vacuum](https://man7.org/linux/man-pages/man1/journalctl.1.html)
- [Linux stat allocation units](https://man7.org/linux/man-pages/man1/stat.1.html)
- [Linux inotify watch limits](https://man7.org/linux/man-pages/man2/inotify_add_watch.2.html)
