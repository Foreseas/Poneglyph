---
name: follow-xdg-base-directory-paths
description: "use this when designing where a command-line tool or local application stores config, data, state and cache files on Linux, macOS and Windows: honoring XDG_CONFIG_HOME, XDG_DATA_HOME, XDG_STATE_HOME and XDG_CACHE_HOME, handling relative/empty env vars, read-only fallbacks and platform-appropriate defaults. Not for container volume mounts."
metadata:
  version: "1.0.0"
  status: "unverified"
  not-checked: "examples were not executed; key facts were re-read against the cited sources on 2026-12-20"
  resources: "references/background.md"
  tags: "programming, xdg, cli, configuration, filesystem, cross-platform"
  example-task: "Refactor a Python CLI that writes everything into ~/.myapp so it follows XDG directories and degrades gracefully when read-only."
---
# Follow XDG Base Directory paths

## Directory roles (XDG Base Directory Spec)
| Variable | Default | Purpose |
|---|---|---|
| `XDG_CONFIG_HOME` | `~/.config` | User configuration files |
| `XDG_DATA_HOME` | `~/.local/share` | Persistent user data |
| `XDG_STATE_HOME` | `~/.local/state` | Logs, history, undo state, index state |
| `XDG_CACHE_HOME` | `~/.cache` | Non-essential cached data (safe to delete) |

## Rules
1. **Treat empty or relative env values as unset** per the XDG specification: only accept an absolute path.
2. **Append a single app subdirectory** (e.g. `<dir>/<appname>`), never dump loose files directly in the home or XDG root.
3. **Allow an explicit app override** (e.g. `APP_CONFIG_DIR`, `--config`) with clear precedence: CLI flag > app env var > XDG env var > platform default.
4. **Support read-only environments**: when state/cache directories are unwritable (containers, web viewers, sandboxes), fall back to an in-memory cache or a read-only mode instead of crashing on startup.
5. **Cross-platform**: use standard libraries (`platformdirs` in Python, `directories` in Rust, `os.UserConfigDir` in Go) on Windows (`%APPDATA%`, `%LOCALAPPDATA%`) and macOS, while still honoring explicit `XDG_*` env vars when set.
6. **Test with isolated temp dirs** by setting `XDG_*` in tests so tests never touch the user's real home directory.

## Pitfalls
- Writing mutable state next to installed package code (fails under system/site-packages installs).
- Accepting relative `XDG_CONFIG_HOME=foo` paths.
- Mixing cache and config so clearing cache wipes user settings.

Background, result format, failure cases and sources: [references/background.md](references/background.md).
