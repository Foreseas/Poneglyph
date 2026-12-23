---
name: handle-etxtbsy-and-atomic-binary-replacement-on-linux
description: "use this when deploying, self-updating, or executing freshly written executable binaries on Linux and encountering ETXTBSY (Text file busy) errors during execve or overwrite. Not for Windows file-locking semantics."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-23"
  resources: "references/background.md"
  tags: "dev, linux, posix, deployment, binaries, concurrency"
  example-task: "A test harness writes a helper binary and immediately spawns it, intermittently failing with errno 26 (ETXTBSY)."
---
# Handle ETXTBSY and atomic binary replacement on Linux

## When to use / not
- Use when installing, updating, or spawning freshly created executables on Linux where concurrent writers or running processes trigger `ETXTBSY`.
- Not for Windows PE file locking (which uses rename-aside semantics rather than POSIX unlink-while-open).

## Steps
1. **Never overwrite a running executable in place** (`open(target, O_WRONLY | O_TRUNC)`): Linux rejects writes to an inode mapped by `execve` with `ETXTBSY`.
2. For **atomic updates**, create an **exclusively opened random sibling file** (`O_CREAT|O_EXCL` via `mkstemp`) in the **same directory/filesystem**, write and verify content plus intended permissions (`fchmod`), `fsync(2)` and close the file descriptor, replace the target via `rename(2)`, and **`fsync(2)` the parent directory** for crash durability.
3. When **spawning a freshly created binary** in multi-threaded processes, close all write file descriptors in the creating thread before calling `execve` and set `O_CLOEXEC` on descriptors (note that `O_CLOEXEC` closes FDs at `exec`, preventing a child's `exec` from keeping the FD open, though a sibling thread's still-open write FD before closing can still trigger `ETXTBSY`).
4. Add a **bounded retry loop** specifically on `ETXTBSY` (e.g. 3–5 attempts with 10–50 ms backoff) around `execve`/`spawn` in build or test runners where short-lived descriptor inheritance can occur.
5. Verify the replacement with `readlink -f` and a version/checksum check after `rename(2)`; already-running instances continue using the unlinked old inode cleanly until restarted.

## Pitfalls
- Creating the temp file in `/tmp` (often `tmpfs`) and calling `rename(2)` to `/usr/local/bin` (different mount) — `rename(2)` fails with `EXDEV` (only a higher-level mover like `mv` or `shutil.move` falls back to a non-atomic copy).
- Forgetting `O_CLOEXEC` in multi-threaded code so another thread's `fork()` briefly holds a writable FD open to the new binary.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
