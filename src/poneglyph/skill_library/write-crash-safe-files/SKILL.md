---
name: write-crash-safe-files
description: Make files that a program saves survive process crashes, kernel panics and power loss without coming back empty, half-written, garbled or silently rolled back, by naming the guarantee each file needs (scratch, atomic replace, durable replace, append log, in-place update, multi-file state), writing whole-file updates as unique same-directory temp file plus flush plus fsync plus rename plus parent-directory fsync, framing logs as length-and-checksum records whose torn tail recovery can detect, treating a failed fsync as lost data instead of retrying it, accounting for macOS, Windows, network and copy-on-write filesystem differences, and proving the protocol with simulated power loss instead of kill -9.
metadata:
  version: "1.0.1"
  tags: "crash-safe-write, crash-safe-files, crash-consistency, atomic-file-write, atomic-write, write-file-atomically, atomic-save, safe-save, save-file-safely, atomic-replace, atomic-rename, rename-trick, write-temp-then-rename, temp-file-rename, replace-file-atomically, os-replace, os-rename, files-move-atomic-move, movefileex, replacefile, durable-write, durability, make-write-durable, fsync, fdatasync, fsync-directory, directory-fsync, fsync-parent-directory, f-fullfsync, flushfilebuffers, sync-to-disk, flush-to-disk, file-sync, page-cache, dirty-pages, write-back-cache, disk-write-cache, drive-lies-about-flush, power-loss, power-failure, power-cut, crash-recovery, file-corrupted-after-crash, corrupted-file-after-power-loss, zero-length-file, empty-file-after-reboot, file-empty-after-crash, file-truncated-after-crash, config-file-corrupted, settings-file-corrupted, json-file-corrupted, state-file-corrupted, settings-lost-after-crash, save-lost-after-reboot, rolled-back-after-reboot, half-written-file, partial-write, partial-file-read, reader-sees-partial-file, torn-write, torn-page, short-write, garbage-at-end-of-file, zeros-at-end-of-file, nul-bytes-in-file, append-not-atomic, o-append, o-trunc, truncate-then-write, write-ahead-log, home-grown-wal, append-only-log, log-file-recovery, record-checksum, crc32c, torn-tail, journal-file, undo-log, redo-log, fsyncgate, fsync-error, fsync-failure, fsync-eio, eio-on-fsync, enospc, retry-fsync, close-error, o-tmpfile, linkat, renameat2, rename-noreplace, rename-exchange, exdev, cross-device-rename, invalid-cross-device-link, symlink-swap, atomic-directory-swap, atomic-symlink-flip, multi-file-atomic-update, lock-file, o-excl, temp-file-cleanup, stale-tmp-files, hard-link-broken-by-rename, permissions-lost-after-save, inotify-rename, config-reload-missed, bind-mount-file-not-updated, sharing-violation-rename-windows, ext4, auto-da-alloc, data-ordered, data-writeback, delayed-allocation, xfs, btrfs, zfs, apfs, ntfs, nfs, network-filesystem, sqlite-instead-of-files, lazyfs, alice, crashmonkey, kill-9-test, power-loss-test, crash-test, persistence-properties"
  requires: "code-reading, test-execution"
  example-task: "Our desktop app saves settings.json and a user library index by opening the file with truncate and writing JSON, and keeps an append-only event log; after laptop battery deaths users report empty settings, a library that reverted to last week, and the app refusing to start because the log ends in garbage. Fix the save paths and log recovery so a crash leaves either the old or the new state, and add tests that simulate power loss."
  resources: "references/durability-protocols.md"
  status: "verified"
  verified-by: "compared the papers by Pillai, Rebello and Mohan, the PostgreSQL fsync page, the Linux man pages and ext4, sysctl and kernel sources, SQLite, LevelDB, LazyFS, Apple and Microsoft documentation and the Go, Rust, libuv and Lucene source; replace with an open reader and directory sync were tried on Windows in Python and Node"
  sources-checked: "2026-12-25"
  not-checked: "no power-loss or crash-state test was run, and the .NET and Java rows were compared with the documentation only"
---

# Write crash-safe files

Use when code creates, replaces, appends to or updates files whose loss or
corruption matters: configuration and settings files, saved documents,
caches that are expensive to rebuild, state and checkpoint files, lock and
PID files, manifests, indexes, downloads that are renamed into place,
generated artefacts other processes pick up, append-only logs and journals,
and any home-grown storage format. Also use when reviewing such code, when
a file comes back empty, truncated, full of NUL bytes or an older version
after a crash or reboot, when a reader sometimes sees a half-written file,
when a log refuses to open after power loss, and when an fsync or close
reports an error. Inputs are every write path (who writes which file, how,
how often and how large), what each file must guarantee after a crash and
when the program tells a user or peer that data is saved, which readers and
watchers consume the files, which operating systems, filesystems, mounts
and runtimes are in play, and the recovery code that runs on start. Produce
a guarantee per file, a write protocol per guarantee with every flush,
sync and rename in order, a defined acknowledgement point, a record format
and recovery rule for logs, an fsync and close error policy, platform
notes for macOS, Windows and network filesystems, and crash tests that
simulate lost unsynced writes.

## Knowledge

A successful `write` only moves bytes into the kernel page cache (or into a
user-space buffer first, if the language buffers). Linux writes dirty pages
back on its own schedule (`vm.dirty_expire_centisecs` defaults to 3000, so
data can sit unwritten for 30 seconds or more) and the drive can hold them
again in a volatile cache. A process crash loses only user-space buffers;
the kernel still writes the page cache out. A kernel panic or power loss
loses everything not forced to stable storage. This is why "it survived
kill -9" says nothing about power loss. `fsync` writes a file's data and
inode metadata through to the device and asks the device to flush its
cache; `fdatasync` skips metadata that is not needed to read the data back
(timestamps) but still persists size changes. Neither persists the
directory entry: the Linux man page states that a newly created file also
needs an `fsync` on its parent directory, and the same applies to the
directory entries changed by `rename` and `unlink`.

Filesystems differ in what survives a crash, and POSIX says little about
it. Pillai et al. (OSDI'14) measured these persistence properties on ext2,
ext3, ext4, reiserfs, btrfs and xfs: multi-block appends and writes were
never atomic, appends were not reliably persisted before a later rename or
before other operations, directory operations were reordered on some
configurations, and single-sector overwrite atomicity sometimes came only
from the disk. Their ALICE tool found 60 crash vulnerabilities in eleven
mature systems (LevelDB, LMDB, GDBM, HSQLDB, SQLite, PostgreSQL, Git,
Mercurial, HDFS, ZooKeeper, VMware); the most common were assuming that
system calls persist in program order and assuming that a call is atomic,
the same mistakes as in shared-memory concurrency. Three applications
(HSQLDB, LevelDB, Mercurial) needed appends to be content-atomic, i.e. never
to show garbage: they check the main data carefully but overlook garbage in
the log. Mohan
et al. (OSDI'18) later found broken rename atomicity and lost fsynced files
in mainline btrfs and other filesystems, so a protocol should not depend on
any guarantee beyond the explicit ones.

Opening an existing file with truncate and rewriting it is the worst way to
save: a crash between truncate and writeback yields an empty or partial
file, and concurrent readers can see it half-written. Write to a new file
and switch names instead. `rename` over an existing name is atomic for
other processes: nobody finds the name missing, and on failure the old
file stays. Crash atomicity is a separate matter. Without an `fsync` of the
new file before the rename, the directory entry can reach disk before the
data, which is the classic ext4 delayed-allocation "zero-length file after
crash"; ext4's default `auto_da_alloc` heuristic detects replace-by-rename
and replace-by-truncate and forces the data out first, which is why the
broken pattern works on most Linux laptops and fails on XFS, other mounts
and other systems. Pillai found the heuristic fixed only three of the bugs
they discovered. Without an `fsync` of the directory after the rename, the
rename itself may be lost, so a save the program already acknowledged
rolls back to the old content after reboot. The full protocol is therefore:
create a uniquely named temp file in the same directory with exclusive
create, write all bytes looping over short writes, flush user-space
buffers, set mode and ownership, `fsync` the file, close it and check the
result, `rename` it over the target, then `fsync` the directory, and only
then report success. Same directory matters because rename cannot cross
filesystems (`EXDEV`) and libraries that fall back to copying lose the
atomicity silently.

Rename creates a new inode, which has side effects that callers notice.
Mode, owner, ACLs and extended attributes of the old file are not carried
over unless copied; hard links to the old file keep the old content; a
symlink target is replaced by a regular file unless the link is resolved
first; a single file bind-mounted into a container keeps showing the old
inode; a watcher registered on the file instead of its directory loses its
watch; and a reader that kept the file open keeps reading the old version,
which is usually what you want. Every crashed save leaves a temp file
behind, so startup must clean up only temp files that match the program's
own naming pattern. On Linux, `O_TMPFILE` creates an unnamed inode that
can be filled, synced and then linked in with `linkat`, so no half-written
named file ever exists; `linkat` does not replace, so replacing still needs
a rename. `renameat2` adds `RENAME_NOREPLACE` (publish only if absent) and
`RENAME_EXCHANGE` (swap two names atomically), where the filesystem
supports them.

Several files cannot be renamed together. State that spans files needs one
atomic pointer: write a new versioned directory or set of files, sync them
and their directory, then atomically switch a single name that points at
them (a symlink renamed over the old symlink, as Kubernetes does for
ConfigMap volumes, or a small manifest or "current" file replaced by the
protocol above; git updates refs through a lock file renamed into place,
and LMDB flips between two meta pages). Readers resolve the
pointer once and read a consistent version; old versions are deleted after
the switch is durable. When updates are frequent, small or interdependent,
Dan Luu's conclusion applies: use SQLite or another embedded database,
whose authors test power loss and I/O errors, rather than a hand-made
protocol.

Logs and in-place formats need detection, not just ordering. An append
grows the size and writes data in separate steps, so after a crash the tail
can hold zeros or stale disk blocks (`data=writeback` on ext3/ext4 allows
this explicitly), or only part of a record. Each record therefore carries
its length and a checksum (LevelDB uses CRC32C over type and payload in 32
KB blocks, with FULL, FIRST, MIDDLE and LAST fragments), and recovery stops
at the first record that fails to verify. A bad record at the tail after a
crash is a torn write and may be truncated; a bad record followed by valid
ones is corruption and must be reported, not truncated away. Do not assume
more than one sector is written atomically: SQLite never assumes atomic
page writes and only assumes, by default, that a write cannot damage bytes
outside its own range ("powersafe overwrite"); PostgreSQL full page writes
and the InnoDB doublewrite buffer exist because database pages tear. An
undo or redo log must itself be synced, with its directory entry, before
the data it protects is touched.

A failed `fsync` means the data is gone, not that it should be retried.
On Linux, ext4, XFS and btrfs mark the failed pages clean, so a second
`fsync` returns success without writing anything (Rebello et al., ATC'20);
ext4 and XFS keep the unwritten new content in the cache, so reads look
fine until the page is evicted, and btrfs reverts to the old content. Since
Linux 4.13 a writeback error is reported to every descriptor open on the
file, and on 4.14 and 4.16 or later the first error reaches even a
descriptor opened after it happened, but each error is still reported only
once, and errors can surface at `close` instead (NFS, quotas). PostgreSQL
retried fsync for about 20 years and lost data after storage errors; it,
MySQL and MongoDB now crash on fsync failure and recover from their logs.
The rule: never retry fsync and continue, never rebuild state from the
page cache, and recover only from what is known durable. For whole-file
replacement the program still holds the bytes, so it can discard the temp
file and redo the protocol on a fresh one; for logs and in-place updates
it must fail the operation or restart and replay.

Platforms add their own rules. On macOS, `fsync` hands data to the drive
but does not make the drive persist it or keep its order; `fcntl` with
`F_FULLFSYNC` does, and `F_BARRIERFSYNC` gives ordering without
durability. Go's `File.Sync`, Rust's `sync_all` and Node's `fs.fsync` (libuv)
use `F_FULLFSYNC` on Apple platforms; plain `fsync` calls from other runtimes
may not. On
Windows, `FlushFileBuffers` is the fsync equivalent, `MoveFileEx` with
`MOVEFILE_REPLACE_EXISTING` (and `MOVEFILE_WRITE_THROUGH` for flushing a
copy-based move) or `ReplaceFile` replaces a file, there is no portable
directory sync, and a replace can fail transiently while another process
(indexer, antivirus, editor) holds the target open without delete
sharing. Some drives, USB sticks and virtualised disks acknowledge flushes
they have not done, and mounts with barriers disabled turn fsync into a
page-cache flush; no protocol survives that, so state the hardware
assumption. Network and FUSE filesystems, cloud-synced folders and object
stores have different rename, locking and close-to-open semantics, and
object stores have no rename at all.

Durability costs latency, so the protocol should match the guarantee. A
regenerable cache can skip all syncs if it validates on read; atomic
replace without durability can drop the directory fsync but never the file
fsync; a log can group commits so one fsync covers many records;
`sync_file_range` is not an integrity operation. Concurrent writers are a
separate problem: rename gives readers an atomic view without locks, but
two writers doing read-modify-write lose updates, so they need a lock file
or advisory lock, and cross-machine writers need the distributed-locks
skill.

Write protocols per guarantee, syscall and runtime mappings, the crash
symptom table, fsync error policies, the log record format and the crash
test matrix are in
[durability protocols](references/durability-protocols.md). Read it when
writing a save path, reviewing one, or building crash tests.

## Method

1. Inventory every file the program writes: path, writer, readers and
   watchers, write pattern (truncate and rewrite, replace, append, in-place
   overwrite, several related files), size and frequency, and the point
   where a user or peer is told the data is saved.
2. Assign each file a guarantee from the reference table: scratch,
   regenerable cache, atomic replace, durable replace, durable append log,
   in-place update, or multi-file state. If a file needs in-place updates
   or multi-file transactions at any real rate, prefer SQLite or the
   existing database over a custom protocol.
3. Write the protocol for each guarantee as an ordered list of operations,
   including user-space flushes, file syncs, directory syncs, renames and
   unlinks. Put it in one helper per guarantee so no call site improvises,
   and make sure every return value (write, flush, sync, close, rename) is
   checked.
4. Fix the acknowledgement point: return success, send the reply or show
   "saved" only after the last sync of the protocol has returned.
5. For logs and custom formats, frame records with length and checksum,
   sync the log and its directory entry before touching data it protects,
   and write recovery that truncates a torn tail but reports a bad record
   followed by good ones. Recovery reads only durable state.
6. Write the error policy: on fsync or close failure of a replace, delete
   the temp file and redo the protocol on a fresh file or fail the save;
   on failure of a log or in-place sync, fail the operation and restart
   and replay; never retry fsync and carry on.
7. Handle side effects of rename: copy mode, owner and attributes that
   must persist, decide on symlink and hard-link targets, watch
   directories rather than files, avoid single-file bind mounts for files
   that are replaced, create temp files exclusively with restrictive
   permissions and a dot-prefixed unique name, and clean up stale temp
   files of your own pattern at startup.
8. Apply platform rules: `F_FULLFSYNC` where macOS durability matters,
   `FlushFileBuffers` and a replace call with a bounded retry on sharing
   errors on Windows, documented weaker guarantees where directory sync or
   flush is unavailable, and no reliance on rename or locking semantics on
   network or synced folders.
9. Test with the reference matrix: trace the system calls of each save
   path and compare them with the written protocol, simulate power loss by
   dropping unsynced writes (LazyFS, or crash-state exploration in the
   style of ALICE), inject EIO and ENOSPC, kill writers at every step, run
   readers concurrently with writers, and check that recovery yields the
   old or the new state and never an empty, partial or garbled one.

## Boundaries and failure modes

Common failures are saving by truncate and rewrite; temp plus rename
without an fsync of the temp file, which works on default ext4 and leaves
zero-length files elsewhere; no directory fsync, so acknowledged saves roll
back; the temp file in `/tmp` or another filesystem, so rename fails with
`EXDEV` or a library silently copies; a fixed temp name shared by two
writers; forgetting to flush a buffered writer before fsync; ignoring short
writes and the return codes of fsync and close; retrying a failed fsync and
trusting the second success; rebuilding state from what the page cache
still returns; appending without checksums so a torn tail is parsed as
data; truncating at the first bad record when valid records follow;
assuming sector or page writes are atomic; trusting kill -9 tests as
power-loss tests; plain `fsync` on macOS for data that must survive power
loss; no retry for Windows sharing violations on replace; losing
permissions, ownership, hard links or symlinks on replace; watchers and
bind mounts that keep the old inode; stale temp files that pile up or are
mistaken for real data; several files updated one by one with no single
commit point; and hand-rolled storage where SQLite would have done.

Making the side effect of a database commit reliable belongs to the
transactional-outbox skill; repeating a save or replay safely to the
idempotency keys skill; mutual exclusion across machines to the
distributed-locks skill; changing a file format that old readers still
read to the API-contract skill; retry budgets for remote storage calls to
the backoff and timeout skill; and slow fsync-heavy paths to the
performance-profiling skill. Designing filesystems or database storage
engines, RAID and replication, backup strategy, encryption at rest and
hardware selection are out of scope, except for stating the hardware
flush assumption.

Completion means every written file has a stated guarantee; each guarantee
has one helper whose operation order matches the reference protocol and
whose system-call trace was checked; success is acknowledged only after
the final sync; logs and custom formats carry length and checksum and
recovery distinguishes torn tails from corruption; fsync and close errors
have a policy that never retries and continues; rename side effects,
temp-file cleanup and platform differences are handled or documented; and
crash tests that drop unsynced writes and inject I/O errors pass for every
save path.
