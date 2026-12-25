# Durability protocols

Use these tables while assigning a guarantee to each file, writing or
reviewing a save path, choosing an error policy and building crash tests.
Filesystem and runtime behaviour quoted here is taken from the cited papers
and documentation; check the platform you run when a row matters, and pin
it with a test.

## 1. Guarantee per file

| Guarantee | Typical files | Protocol | Survives power loss as |
| --- | --- | --- | --- |
| Scratch | temp output, build intermediates | plain writes, no sync | anything; never read after restart without regenerating |
| Regenerable cache | thumbnails, derived indexes, HTTP cache | temp + rename, no syncs, plus a checksum or version stamp validated on read | old, new, empty or garbage; reader detects and rebuilds |
| Atomic replace | UI layout, recent-files list, non-critical settings | temp + fsync(temp) + rename | old or new; may roll back to old after an acknowledged save |
| Durable replace | settings, saved documents, state and checkpoint files, manifests | temp + fsync(temp) + rename + fsync(dir), then acknowledge | the acknowledged version |
| Durable new file | uploaded file, exported artefact, new log segment | create + write + fsync(file) + fsync(dir), for every newly created directory up to an existing durable one | present with full content once acknowledged |
| Durable append log | event log, WAL, journal, audit trail | framed records + fdatasync (group commit) + fsync(dir) when the file is created | all acknowledged records; torn tail detectable |
| In-place update | page-structured stores, large binary files | undo or redo log synced before the overwrite, checksummed pages, or copy-on-write | the last committed version via log recovery |
| Multi-file state | asset bundles, versioned config sets, index plus blobs | write new version set + sync files and directory + atomically switch one pointer (symlink rename, manifest replace, RENAME_EXCHANGE) + sync pointer's directory | one complete version, never a mix |

If a file needs in-place updates, multi-file transactions or frequent small
durable writes, the default answer is SQLite (or the database already in
use) rather than one of the custom rows above.

## 2. Durable replace, step by step

| # | Operation | Why | Skip it and |
| --- | --- | --- | --- |
| 1 | Resolve target: `lstat`; decide symlink policy (resolve with realpath or refuse); capture mode, owner, xattrs to preserve | rename replaces the symlink itself and creates a new inode | config symlinked into dotfiles repo becomes a regular file; permissions reset |
| 2 | Create temp in the same directory: unique dot-prefixed name (pid + random), `O_CREAT\|O_EXCL`, mode 0600 or the final mode | rename is atomic only within one filesystem; `O_EXCL` refuses pre-planted symlinks; dot prefix hides it from globs and loaders | `EXDEV`, silent copy fallback, symlink attack, two writers sharing one temp |
| 3 | Write all bytes, looping on short writes | `write` may accept fewer bytes than asked | truncated file that looks complete |
| 4 | Flush user-space buffers (`fflush`, `flush()`, `BufferedWriter.flush`) | language buffers are not seen by fsync | fsync persists a prefix |
| 5 | `fchmod` / `fchown` / copy xattrs | the new inode does not inherit them | lost permissions, ACLs, ownership |
| 6 | `fsync` (or `F_FULLFSYNC` on macOS, `FlushFileBuffers` on Windows) on the temp file; check the result | data must be durable before a name points at it | zero-length or garbage target after crash on filesystems without the ext4 `auto_da_alloc` heuristic |
| 7 | `close`, check the result | NFS and quota errors can appear only at close | silent loss on network filesystems |
| 8 | `rename(temp, target)` (Windows: `MoveFileEx` with `MOVEFILE_REPLACE_EXISTING`, or `ReplaceFile`) | atomic switch for readers | readers see partial files |
| 9 | `open(dir, O_RDONLY\|O_DIRECTORY)` + `fsync`; check the result | the rename is a directory change | acknowledged save rolls back after reboot |
| 10 | Acknowledge | durability point reached | "saved" shown for data that can vanish |
| on error | unlink temp; for fsync or close errors redo from step 2 on a fresh file or fail the save | the failed temp's pages may be marked clean | broken temp file renamed into place |

Linux alternative for steps 2 to 8: `open(dir, O_TMPFILE|O_WRONLY)`, write,
fsync, then `linkat(fd, "", AT_FDCWD, tmpname, AT_EMPTY_PATH)` (or the
`/proc/self/fd/N` form with `AT_SYMLINK_FOLLOW` without
`CAP_DAC_READ_SEARCH`) and rename the linked name over the target;
`linkat` never replaces. `renameat2(..., RENAME_NOREPLACE)` publishes only
if the target is absent; `RENAME_EXCHANGE` swaps two existing names; both
need filesystem support and fail with `EINVAL` otherwise.

## 3. Runtime mapping

| Runtime | Exclusive temp | Flush + file sync | Replace | Directory sync | Unsafe default to avoid |
| --- | --- | --- | --- | --- | --- |
| C / POSIX | `mkstemp` or `open(O_CREAT\|O_EXCL)` in target dir | `fflush` + `fsync(fileno(f))` | `rename` | `open(dir, O_RDONLY)` + `fsync` | `fopen(path, "w")` |
| Python | `tempfile.mkstemp(dir=d, prefix=".name.")` | `f.flush()` + `os.fsync(f.fileno())`; macOS durable: `fcntl.fcntl(fd, fcntl.F_FULLFSYNC)` | `os.replace` (raises on cross-device; `shutil.move` copies instead) | `fd = os.open(d, os.O_RDONLY)`; `os.fsync(fd)` (POSIX only) | `open(path, "w")`, `json.dump` straight to the target |
| Go | `os.CreateTemp(dir, ".name-*")` | `f.Sync()` (uses `F_FULLFSYNC` on Apple platforms) | `os.Rename` | `d, _ := os.Open(dir); d.Sync()` (POSIX) | `os.WriteFile` truncates in place |
| Rust | `OpenOptions::new().write(true).create_new(true)` | `write_all` + `sync_all()` (uses `F_FULLFSYNC` on Apple platforms) | `std::fs::rename` | `File::open(dir)?.sync_all()` (Unix) | `std::fs::write` truncates in place |
| Java | `Files.createTempFile(dir, ".name", ".tmp")` | `FileChannel.force(true)` | `Files.move(tmp, target, ATOMIC_MOVE)` (replacing an existing target is implementation specific; replaces on Unix) | `FileChannel.open(dir, READ).force(true)` works on Linux and macOS, throws on Windows; Lucene tolerates that | `Files.write` defaults to `TRUNCATE_EXISTING` |
| Node.js | `fs.openSync(tmp, "wx", 0o600)` | `fs.fsyncSync(fd)` (uses `F_FULLFSYNC` on Apple platforms) | `fs.renameSync` | `fs.fsyncSync(fs.openSync(dir, "r"))` (POSIX; fails on Windows) | `fs.writeFile` truncates in place |
| .NET | `new FileStream(tmp, FileMode.CreateNew)` | `Flush(flushToDisk: true)` | `File.Move(tmp, path, overwrite: true)` or `File.Replace` (keeps the replaced file's attributes) | none; document weaker guarantee | `File.WriteAllText` truncates in place |

Windows notes: replace can fail with access denied or sharing violation
while another process holds the target open without `FILE_SHARE_DELETE`
(search indexer, antivirus, sync clients, editors); retry a bounded number
of times with backoff and surface the failure. `MOVEFILE_WRITE_THROUGH`
makes a copy-based move flush before returning. There is no directory
fsync through these APIs; NTFS journals metadata on its own schedule, so an
acknowledged replace can roll back to the old version but should not tear.

## 4. Crash symptom table

| Pattern in code | State after power loss or panic | Symptom users report |
| --- | --- | --- |
| `open(O_TRUNC)` + write | empty, partial, or old size with zero-filled blocks | "settings empty after battery died", JSON parse error at start |
| temp + rename, no fsync of temp | target zero-length or partly written; old content gone | "zero-length file after crash" on XFS, btrfs, non-default ext4 mounts, other OSes |
| temp + fsync + rename, no dir fsync | old version back, or temp left beside target | "my save reverted to an older version after reboot" |
| create + fsync, no dir fsync | file missing entirely | "new log segment vanished", store unavailable (LevelDB ldb files, ZooKeeper logs in Pillai) |
| temp in `/tmp` or another mount | `EXDEV`, or library copy that readers see half-done | "Invalid cross-device link", partial reads in production only |
| fixed temp name, two writers | interleaved bytes, rename of a missing file | sporadic corrupt file or ENOENT under concurrency |
| append without length and checksum | garbage or zeros at tail, half a record | app refuses to start, "unexpected end of input", phantom records |
| recovery truncates at first bad record | valid later records discarded | silent loss of acknowledged data after an unrelated bit flip |
| multi-sector in-place overwrite | mix of old and new sectors (torn page) | checksum failures, impossible field combinations |
| several files updated one by one | index points at missing or newer blob | "file referenced but not found" after crash |
| fsync error retried, then success trusted | page marked clean, never written | data correct until cache eviction or reboot, then stale or missing |
| plain `fsync` on macOS | data still in drive cache, possibly reordered | loss after power cut despite "synced" |
| success shown before final sync | anything above | users lose work the app said was saved |
| replace via rename on bind-mounted file | container still sees old inode | "config updated on host, container ignores it" |
| watcher on the file, not the directory | watch dropped after first replace | "hot reload works once" |

## 5. What not to assume

| Assumption | Reality | Source |
| --- | --- | --- |
| `write` returned, so data is on disk | page cache; written back after `dirty_expire_centisecs` (default 3000, i.e. 30 s) or later | Linux VM sysctls, LWN "Ensuring data reaches disk" |
| `fsync(file)` persists its name | needs `fsync` of the parent directory | fsync(2) |
| system calls persist in program order | appends, renames and directory operations can be reordered depending on filesystem and mount | Pillai et al. OSDI'14 Table 1 |
| appends are atomic or never show garbage | multi-block appends are not atomic; tails can hold zeros or stale data | Pillai et al.; ext4 `data=writeback` docs |
| rename is atomic on crash | atomic for concurrent processes; crash atomicity depends on prior fsync and has had filesystem bugs | rename(2); Mohan et al. OSDI'18 |
| a 4 KB page write is atomic | only bytes outside the written range are reasonably safe; pages tear | SQLite powersafe overwrite and torn pages |
| retrying fsync after EIO is safe | failed pages are marked clean; retry succeeds without writing | Rebello et al. ATC'20; PostgreSQL wiki |
| fsync on macOS reaches the medium | needs `F_FULLFSYNC` | Apple fsync(2), fcntl(2) |
| a successful flush means the device persisted | some drives, USB sticks and virtual disks acknowledge early; `nobarrier` disables flushes | SQLite "How To Corrupt", LWN |
| kill -9 tests cover crashes | kernel still writes the page cache; only power-loss simulation drops unsynced data | Jepsen LazyFS rationale |

## 6. Error policy

| Failure | Whole-file replace | Append log / WAL | In-place or page store |
| --- | --- | --- | --- |
| short write | continue writing remainder | continue writing remainder | continue writing remainder |
| `ENOSPC` / `EDQUOT` on write, fsync or close | unlink temp, keep old file, report | stop accepting writes, report; do not ack | stop, report; recover from log on restart |
| `EIO` on fsync or close | unlink temp, redo on a fresh temp once, else fail the save; old file still intact | fail the operation; restart and replay from the last durable point | crash and recover from the log; never trust cached pages |
| rename fails | unlink temp, keep old file; on Windows retry sharing errors with a bound | not applicable | not applicable |
| directory fsync fails | treat as not durable; report or retry the whole protocol | treat new segment as not durable | treat as not durable |
| checksum failure at log tail after crash | not applicable | truncate the torn tail, log it | not applicable |
| checksum failure with valid records after it | not applicable | stop and report corruption; do not truncate | stop and report; restore from backup or replica |

## 7. Log record format

Recipe, after the LevelDB log format and SQLite journal practice:

- File header: magic number, format version, creation id; synced with the
  directory entry when the file is created.
- Record: `crc32c(type + payload)` (4 bytes), `length` (2 to 4 bytes),
  `type` (FULL, FIRST, MIDDLE, LAST for fragments), payload. LevelDB packs
  records into 32 KB blocks so a reader can resynchronise at the next block
  boundary.
- Never start a record header that does not fit before a block boundary;
  pad with zeros, which readers skip.
- Commit point: a record (or a commit marker) counts only once its bytes
  verify and the fsync that covered it returned; acknowledge after that.
- Group commit: batch records from many requests and issue one
  `fdatasync`; preallocating the file keeps `fdatasync` from also writing
  size metadata on every append.
- Recovery: read forward, verify each checksum and length; at the first
  failure, if nothing valid follows, truncate there (torn tail); if valid
  records follow, report corruption.
- Rotation: create the new segment, sync it and its directory, then
  switch the "current" pointer with the durable replace protocol, then
  delete old segments and sync the directory.

## 8. Crash test matrix

| Test | How | Proves |
| --- | --- | --- |
| Protocol trace | `strace -f -e trace=%file,%desc,fsync,fdatasync,rename,renameat2` on each save path; compare with the written protocol | order of write, sync, close, rename, dir sync; no truncate on targets |
| Lost unsynced writes | run on LazyFS, kill the process, send `lazyfs::clear-cache`, restart and verify | data acknowledged after sync survives; nothing depends on unsynced data |
| Crash-state exploration | record the syscall trace and replay every legal prefix and reordering (ALICE-style) or use a write-logging block device | recovery handles every crash state, not just one |
| Torn writes | LazyFS torn-op / torn-seq faults, or truncate and corrupt log tails in a fixture | tail truncation and corruption reporting are correct |
| I/O errors | device-mapper error or flakey targets, a tiny tmpfs for ENOSPC, or an fs wrapper in unit tests that fails fsync and close | error policy: no ack, no retry-and-continue, temp cleaned |
| Process kill at each step | kill between every step of the protocol | old or new state, stale temp cleaned at start |
| Concurrent readers | readers loop while writers replace | readers never see partial content |
| Concurrent writers | two writers read-modify-write | lock prevents lost updates; unique temp names |
| Rename side effects | targets that are symlinks, hard links, read-only, owned by another user, bind-mounted, watched | documented behaviour holds |
| Cross-platform | macOS with `F_FULLFSYNC` path, Windows with a reader holding the file open | platform branches execute |
| Real power loss (when it matters) | pull power on the target hardware with a verifier such as diskchecker-style tools | the device honours flushes |

## Sources

- Thanumalayan Sankaranarayana Pillai et al., "All File Systems Are Not
  Created Equal: On the Complexity of Crafting Crash-Consistent
  Applications", OSDI 2014,
  https://www.usenix.org/system/files/conference/osdi14/osdi14-paper-pillai.pdf
  (persistence properties table, ALICE, 60 vulnerabilities, safe rename and
  safe file flush, append content-atomicity, directory fsync).
- Dan Luu, "Files are hard", https://danluu.com/file-consistency/ and
  "Files are fraught with peril", https://danluu.com/deconstruct-files/
  (undo-log walk-through with checksums and directory fsync, rename and
  append myths, fsync error handling, drives that ignore flushes, use a
  database).
- Jeff Moyer, "Ensuring data reaches disk", LWN 2011,
  https://lwn.net/Articles/457667/ (buffering layers, temp + fsync +
  rename + directory fsync, errors at fsync and close, barriers).
- Jonathan Corbet, "PostgreSQL's fsync() surprise", LWN 2018,
  https://lwn.net/Articles/752063/ and PostgreSQL wiki "Fsync Errors",
  https://wiki.postgresql.org/wiki/Fsync_Errors (pages marked clean,
  errseq reporting by kernel version, PANIC on fsync failure).
- Anthony Rebello et al., "Can Applications Recover from fsync Failures?",
  USENIX ATC 2020, https://www.usenix.org/system/files/atc20-rebello.pdf
  (ext4, XFS, btrfs behaviour after fsync failure; Redis, LMDB, LevelDB,
  SQLite, PostgreSQL outcomes; recover only from durable state).
- Jayashree Mohan et al., "Finding Crash-Consistency Bugs with Bounded
  Black-Box Crash Testing", OSDI 2018,
  https://www.usenix.org/conference/osdi18/presentation/mohan (broken
  rename atomicity, lost persisted files, bugs after fsync-related calls).
- Linux man pages fsync(2), rename(2), open(2) (`O_TMPFILE`, `O_EXCL`),
  close(2), sync_file_range(2), https://man7.org/linux/man-pages/; Linux
  ext4 admin guide (`auto_da_alloc`, `data=` modes, `commit=`),
  https://docs.kernel.org/admin-guide/ext4.html.
- Apple fsync(2) and fcntl(2) (`F_FULLFSYNC`, `F_BARRIERFSYNC`); Go
  commit "internal/poll: use F_FULLFSYNC fcntl for FD.Fsync on OS X"
  (golang/go#26650); Rust PR "Fix sync_all on macos/ios" (rust-lang/rust#60121).
- Microsoft Learn: MoveFileExW, FlushFileBuffers, FILE_RENAME_INFO,
  https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-movefileexw.
- SQLite, "How To Corrupt An SQLite Database File",
  https://www.sqlite.org/howtocorrupt.html, and "Powersafe Overwrite",
  https://www.sqlite.org/psow.html (drives that lie about sync, torn
  pages, blast radius).
- LevelDB log format, https://github.com/google/leveldb/blob/main/doc/log_format.md.
- LazyFS, https://github.com/dsrhaslab/lazyfs, and Jepsen "Request for a
  Lazy Filesystem", https://jepsen.io/filesystem (dropping unsynced writes
  to simulate power loss; kill -9 is not enough).
- SKILL.md and helper patterns: nradawg/durable-replace (Node durable
  replace receipt, Windows weaker guarantee), Shekyl `atomic.rs`
  (tmp, fsync, rename, fsync parent), getsentry/cli PR #1144 (atomic
  SKILL.md writes so agents never read partial frontmatter, mutation-checked
  test), deepseek-harness `atomic-write` (exclusive temp, mode, lock file;
  shows the "atomic, not durable" trade-off).
