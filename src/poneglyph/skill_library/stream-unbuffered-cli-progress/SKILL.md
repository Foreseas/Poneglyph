---
name: stream-unbuffered-cli-progress
description: "use this when a command-line script or wrapper produces live progress output that appears delayed, garbled or missing when piped, redirected or run on Windows PowerShell: disabling stdio buffering, flushing per step, writing progress to stderr, handling Windows virtual terminal escape codes safely, and degrading cleanly on non-TTY output. Not for structured server logging."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "programming, cli, stdout, buffering, terminal, windows"
  example-task: "Fix a Python CLI wrapped by PowerShell whose progress lines only appear after the run finishes."
---
# Stream unbuffered CLI progress

## Steps
1. **Disable output buffering** when live feedback matters:
   - Python: run with `python -u` or set `PYTHONUNBUFFERED=1`, or call `print(..., flush=True)` / `sys.stdout.reconfigure(line_buffering=True)`.
   - Other runtimes: flush after each progress line when stdout is piped (C stdio switches from line-buffered to block-buffered when not a TTY).
2. **Separate progress from data**: send human progress/status lines to `stderr` and machine-readable results to `stdout` so pipes stay clean.
3. **Include timestamps and step labels** (`[14:02:11] step 2/5: fetching...`) so users can tell the tool is alive and where time goes.
4. **Handle non-TTY and NO_COLOR**: check `isatty()` and the `NO_COLOR` environment variable; disable spinners, carriage-return overwrites (`\r`) and ANSI colours when redirected to a file or log.
5. **Windows terminal safety**: enable UTF-8 (`PYTHONUTF8=1` / console code page) and avoid raw ANSI sequences unless VT processing is supported; fall back to plain ASCII characters (`-`, `->`, `OK`) on legacy consoles.
6. **Flush before exit** and on error paths so the last diagnostic line is never lost.

## Pitfalls
- Progress works in an interactive terminal but stalls completely in CI or when wrapped by another script.
- Mixing `\r` progress bars into log files creates unreadable lines.
- Non-ASCII box-drawing or emoji characters crashing on Windows cp1252 consoles.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
