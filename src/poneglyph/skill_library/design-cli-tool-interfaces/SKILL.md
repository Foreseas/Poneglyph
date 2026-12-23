---
name: design-cli-tool-interfaces
description: "Use this when building a command-line tool that people and scripts use. Covers exit codes, stdout for data vs stderr for messages, --json output, non-interactive mode and TTY detection, config precedence (flags > env > file), idempotent commands, dry-run, and stable output for scripting."
metadata:
  version: "1.0.1"
  tags: "cli-design, exit-codes, stdout-stderr, json-output, tty, command-line, ux"
  example-task: "Our internal CLI prints progress and results mixed on stdout, always exits 0, and prompts even in CI. Fix the interface for scripting."
  status: "unverified"
  evaluation: "blind paired evaluation 2026-12-13: 1 probe, with-skill 20/20 vs 20/20 without"
  not-checked: "versions and defaults not re-read for this draft"
---

# Design cli tool interfaces

## Decision table

| Situation | Do |
| --- | --- |
| Data output | stdout only; logs, progress and prompts go to stderr |
| Scripting | --json (stable schema) and meaningful exit codes (0 ok, 1 error, 2 usage) |
| Prompts | only when stdin is a TTY; --yes/--no-input for automation, fail instead of hanging |
| Destructive commands | --dry-run and confirmation, idempotent where possible |

## Commands and code

```python
import sys, json
def main():
    if not args.yes and sys.stdin.isatty():
        print('Delete 12 files? [y/N] ', end='', file=sys.stderr, flush=True)  # input(prompt) writes to stdout
        if input() != 'y': return 1
    elif not args.yes: print('refusing without --yes in non-interactive mode', file=sys.stderr); return 2
    result = do_work()
    print(json.dumps(result) if args.json else human(result))
    return 0
sys.exit(main())
```

## Pitfalls

- Colors and spinners in non-TTY output corrupt logs and parsers; respect NO_COLOR and isatty.
- Changing human output format is fine; changing --json schema breaks scripts, so version it.
- Reading secrets from flags exposes them in shell history and ps; accept them via env or stdin.
- Signal handling: Ctrl+C should exit promptly with code 130 and clean up temp files.
