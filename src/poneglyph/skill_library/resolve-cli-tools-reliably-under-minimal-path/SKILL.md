---
name: resolve-cli-tools-reliably-under-minimal-path
description: "use this when scripts, cron jobs, systemd units or CI steps fail with 'command not found' or FileNotFoundError, or pick the wrong tool version (for example system rustc or python instead of the user-installed one) because PATH differs from your interactive shell. Not for packaging tools system-wide."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-21"
  resources: "references/background.md"
  tags: "path, environment, cron, toolchains, scripting"
  example-task: "A Python health check calls a tool installed in ~/.local/bin and fails under cron; a Rust build uses system rustc 1.85 instead of the rustup one."
---
# Resolve CLI tools reliably under minimal PATH

## When to use / not
- Use for any non-interactive execution context.
- Not for system package management.

## Steps
1. Print ONLY selected, redacted diagnostics in the failing context (`printf '%s\n' "$PATH"`, `command -v tool`, `tool --version`—NEVER dump full `env`, which leaks API tokens and secrets into logs!).
2. In Python, resolve from trusted executable directories (`shutil.which("tool", path=trusted_path)` or an explicit verified absolute path), failing with a clear message if missing.
3. In shell scripts, build `PATH` from trusted non-world-writable directories without empty entries (`:` at start/end or `::` means current working directory `.`!): e.g. `PATH="/usr/local/bin:/usr/bin:/bin${HOME:+:$HOME/.local/bin}"`.
4. For toolchains, prefer the manager's shim/explicit path (rustup, pyenv, nvm) and pin versions (rust-toolchain.toml, .python-version).
5. In cron set PATH= at the top of the crontab; in systemd use Environment=PATH=... (see write-systemd-services).
6. Add a startup self-check that logs tool path and version.

## Pitfalls
- Hard-coding /usr/bin paths: breaks on other machines.
- Relying on .bashrc: not sourced in non-interactive shells.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
