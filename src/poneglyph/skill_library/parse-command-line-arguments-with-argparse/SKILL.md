---
name: parse-command-line-arguments-with-argparse
description: "use this when you build a Python command-line tool and need clear arguments with argparse: positionals, options, types, choices, defaults, subcommands, mutually exclusive groups, help text and exit codes. Not for full-screen terminal UIs."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "python, argparse, cli-tools, scripting, usability"
  example-task: "Build a tool with export and import subcommands, a required path and a --dry-run flag."
---
# Parse command-line arguments with argparse

## When to use / not
- Use for Python CLIs that should stay stdlib-only.
- Not for TUIs.

## Steps
1. Create the parser: p = argparse.ArgumentParser(description="...", formatter_class=argparse.ArgumentDefaultsHelpFormatter).
2. Add arguments with types and limits: p.add_argument("--limit", type=int, default=100, choices=range(1, 1001), metavar="N").
3. Flags: p.add_argument("--dry-run", action="store_true").
4. Subcommands: sub = p.add_subparsers(dest="cmd", required=True); each subparser sets set_defaults(func=handler).
5. Conflicting boolean flags: `g = p.add_mutually_exclusive_group(); g.add_argument("--json", action="store_true"); g.add_argument("--csv", action="store_true")` (without `action="store_true"`, argparse expects a value argument!).
6. Exit codes: argparse exits 2 on usage errors; return 0 on success and 1 on runtime errors from `main()`, and propagate the return code via `raise SystemExit(main())`.

## Pitfalls
- type=bool: any non-empty string becomes True; use store_true.
- Validating paths only later: use a type function that raises argparse.ArgumentTypeError.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
