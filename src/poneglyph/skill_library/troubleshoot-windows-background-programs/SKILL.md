---
name: troubleshoot-windows-background-programs
description: "use this when a Windows PC behaves oddly because of something running in the background, such as keys or game input not working, apps closing by themselves, slowdowns or pop-ups: finding the responsible process, its parent and its autostart entry or scheduled task, and disabling it reversibly without exposing secrets. Not for malware removal."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-17"
  resources: "references/background.md"
  tags: "it-support, windows, autostart, scheduled-tasks, troubleshooting, processes"
  example-task: "Typing works but movement keys do nothing in a game; find the background tool that interferes."
---
# Troubleshoot Windows background programs

## When to use / not
- Use for unexpected behaviour likely caused by an installed helper, remapper, updater or scheduled task.
- Not for suspected malware (use a dedicated security scan and get expert help).

## Steps
1. **Describe the symptom precisely**: what fails, since when, in which apps; does it happen in safe mode or a clean boot?
2. **Look for input tools first** when keys behave differently per app: keyboard layout switchers, hotkey tools, macro or remapping software, overlay apps.
3. **List processes** (Task Manager details, or `Get-Process`), sorted by start time; note unknown ones.
4. **Find the parent and origin**: Process Explorer or `Get-CimInstance Win32_Process` shows parent process and command line.
5. **Find what starts it**: Task Manager → Startup apps, `shell:startup` folders, Run registry keys, Services, Task Scheduler (`Get-ScheduledTask`); Autoruns shows all in one place.
6. **Disable nonessential entries reversibly**: verify the entry is nonessential (never disable core Windows, security or hardware drivers blindly), then disable — do not delete — the startup entry or scheduled task (`Disable-ScheduledTask`) and log how to re-enable it.
7. **Test** after a reboot; re-enable if no effect.
8. **Protect secrets**: redact command-line arguments/tokens (e.g. from `Win32_Process.CommandLine`), environment variables and registry values before sharing logs; show only the specific non-sensitive fields needed.

## Pitfalls
- Deleting tasks or files instead of disabling — hard to undo.
- Ending a process without disabling its scheduler entry; it comes back.
- Running random "optimiser" tools.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
