# Poneglyph

A shared skill browser for AI agents.

[![CI](https://github.com/Foreseas/Poneglyph/actions/workflows/ci.yml/badge.svg)](https://github.com/Foreseas/Poneglyph/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

A *skill* is a short guide for one kind of task, for example "store passwords safely" or "write meeting minutes".
Poneglyph has 1,316 of them, for code, security, data and operations, but also for office work, household, travel, money and health.
Your AI agent searches, chooses and reads the one that fits.

## Install

Copy this sentence to your AI agent:

> Set up Poneglyph from https://github.com/Foreseas/Poneglyph

The agent then runs this installer. You can also run it yourself; it only needs Python 3.10 or newer.

Linux and macOS:

```sh
curl -fsSL https://raw.githubusercontent.com/Foreseas/Poneglyph/main/tools/install.py | python3
```

Windows (Command Prompt):

```bat
curl -fsSL https://raw.githubusercontent.com/Foreseas/Poneglyph/main/tools/install.py -o "%TEMP%\poneglyph-install.py" && py "%TEMP%\poneglyph-install.py"
```

It adds one skill file for each agent it finds (Claude Code, Codex, Cursor, Gemini CLI, Grok CLI) and changes no settings. Start a new agent
session afterwards. To update, run it again. [Removing, MCP, pipx and more](docs/install.md)

## How it works

```console
$ poneglyph find "csv export excel"
8 of 1316 skills for "csv export excel", best match first. Choose by the text, not by the place in the list:
- export-csv-safely  (tested, helped)
  When generating CSV or spreadsheet exports from user-controlled data, especially files opened in Excel, LibreOffice ...
...
$ poneglyph open export-csv-safely
```

The program searches, the agent chooses from the list. When nothing fits, the list says so. The search runs on your computer,
without network or model calls. `poneglyph serve` opens the library in your browser, and `poneglyph -h` shows all commands.
If your terminal does not find `poneglyph`, use the full path that the installer printed.

## How good is it?

- **Finding:** for 98 % of 540 held-out questions, the right skill was among the eight shown ([details](docs/search-v2-proof.md)).
- **Better results:** there are first hints, but no proof yet ([what was tested](docs/what-was-tested.md)).
- **Content:** most skills were not checked against their sources; those that were checked or tested say so. Health and first-aid skills
  do not replace professional advice.

## Documentation

- [Install, update, remove](docs/install.md)
- [Search and open skills](docs/search.md)
- [Sources](docs/sources.md): add your own skills and notes
- [MCP contract](docs/mcp-contract.md)
- [Library format](docs/library-format.md), [variants](docs/variants.md), [lint](docs/lint.md) and [lockfile](docs/lockfile.md)

## Lint discovery check

`poneglyph lint --discovery` runs each linted skill's `metadata.example-task` as a search through the same ranking path as `poneglyph find`. It warns (`discovery-top3`) when that skill is not among the top 3 results, or when the query produces no match. The warning names the rank (or `no match`) and the skill keys that ranked above it. Skills without an `example-task` are skipped. The check is opt-in: without `--discovery`, lint is unchanged. `--rule discovery-top3` or `--category discovery` also enables the check. When you pass explicit paths, ranking uses the skills under those paths. Details: [lint](docs/lint.md).
- [Development](docs/development.md) and [all commands](docs/development.md#commands-in-detail)
- [Troubleshooting](docs/troubleshooting.md)

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 Foreseas.
