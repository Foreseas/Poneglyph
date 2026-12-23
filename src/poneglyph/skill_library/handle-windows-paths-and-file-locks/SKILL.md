---
name: handle-windows-paths-and-file-locks
description: "Use this when code running on Windows fails with path too long, sharing violations, access denied on delete/rename, reserved names, or case issues. Covers MAX_PATH and long path support, file sharing modes, antivirus/indexer locks, retry strategies, reserved device names, and cross-platform path handling."
metadata:
  version: "1.0.1"
  tags: "windows-files, max-path, sharing-violation, file-locks, long-paths, cross-platform, dotnet"
  example-task: "Our .NET build tool fails on Windows with 'The process cannot access the file because it is being used by another process' and with paths longer than 260 characters. Fix it."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 19/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Handle windows paths and file locks

## Decision table

| Situation | Do |
| --- | --- |
| Paths > 260 chars | enable LongPathsEnabled in registry/Group Policy + longPathAware manifest (.NET Core supports it by default when the OS setting is on) |
| Reading a file another process writes | open with FileShare.ReadWrite (and Delete if needed) |
| Delete/rename fails transiently (antivirus, indexer, Explorer) | retry with short backoff for ERROR_SHARING_VIOLATION/ACCESS_DENIED |
| Names from users | reject reserved names (CON, PRN, AUX, NUL, COM1-9, LPT1-9), trailing dots/spaces, and :*?"<>\| |

## Commands and code

```csharp
using var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite | FileShare.Delete);
for (var i = 0; ; i++) {
    try { File.Move(tmp, dest, overwrite: true); break; }
    catch (IOException ex) when ((ex.HResult & 0xFFFF) == 32 && i < 5) { await Task.Delay(50 * (i + 1)); }  // sharing violation
}
# PowerShell (admin): Set-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem LongPathsEnabled 1
```

## Pitfalls

- Windows file systems are case-insensitive by default; two files differing only in case collide when cloned.
- Path.Combine with an absolute second argument discards the first; validate inputs.
- Git on Windows needs core.longpaths=true separately from the OS setting.
- Memory-mapped or executing files (DLLs in use) cannot be replaced; stop the process or use rename-then-replace.
