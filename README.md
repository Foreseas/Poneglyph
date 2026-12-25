# Poneglyph

A shared skill browser for AI agents.

[![CI](https://github.com/Foreseas/Poneglyph/actions/workflows/ci.yml/badge.svg)](https://github.com/Foreseas/Poneglyph/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

A *skill* is a Markdown file (`SKILL.md`) with step-by-step guidance for one kind of task, for
example "store passwords safely" or "add retries with backoff". Poneglyph lets an agent (or you)
find the right skill for a task and read it, through a command line, a small local web UI, or the
MCP tools `skill_list`, `skill_search` and `skill_open`.

## Set up with one sentence

Copy this sentence to your AI agent:

> Set up Poneglyph from https://github.com/Foreseas/Poneglyph

The agent runs the installer below. It puts the program in its own folder and writes one skill file
`poneglyph/SKILL.md` into the skill folder of each AI agent it finds on your computer, so later sessions
know how to search and open skills. It needs Python 3.10 or newer, but no pip, pipx, uv or git, and it
does not change any configuration file. Claude Code asks before it runs a command; the installer prints the one rule that
allows `poneglyph find` without asking, and leaves it to you to add it.

An agent asks with one command and gets one of three answers: a skill, a choice, or a clear no.

```console
$ poneglyph find "export a csv for excel"
[poneglyph] library/export-csv-safely · tested on 1 question: 20/20 with it, 14/20 without
[poneglyph] file: .../skill_library/export-csv-safely/SKILL.md
[poneglyph] same task: library/prevent-csv-formula-injection-when-exporting-user-generated-data

# Export CSV safely
...

$ poneglyph find "heat stroke first aid"
One skill could fit "heat stroke first aid". Open it only if its description fits:
1. library/prevent-heat-exhaustion-and-recognize-heatstroke-warning-signs  (checked against sources on 2026-12-23)
   use this when working, exercising, or traveling in high heat and humidity and needing to prevent heat illness, ...
Read one with: poneglyph open library/prevent-heat-exhaustion-and-recognize-heatstroke-warning-signs
If none fits, continue without a skill.

$ poneglyph find "book a table for two"
No clear skill for "book a table for two" (1182 searched).
...
```

Health and first-aid skills are never opened directly; their descriptions are always read first. `search` prints a ranked list
instead, and `open NAME` one skill in full. Queries can be English or German.

## Why

- **1,182 general skills.** Security, APIs, distributed systems, data, testing, front end and Roblox games, but also household, garden,
  health, travel, money and office work, plus your own folders of skills and notes. `poneglyph categories --topics` shows what is there.
- **It says how well each skill was checked.** 41 skills were compared with the sources they cite, 42 more in part. 244 others
  were tried in a blind test with one question each: 116 gave a better answer, 128 did not. The other 855 are not checked yet, and every
  result says so.
- **It says no.** On held-out questions without a matching skill, 92 % get a clear "no skill" instead of a random hit
  ([what was measured](docs/search-v2-proof.md)).
- **Nothing to run but Python.** Pure standard library: no runtime dependencies, no network calls
  and no model calls at search time.

Does it make an agent better? In a blind A/B test with 38 software-engineering tasks, the agent with the skill browser won 22,
lost 13 and tied 3 against the same agent without it (mean score 18.1 vs. 17.7 out of 20). That is a hint, not proof: with no real
difference, a result this uneven comes up about one time in six (sign test, p = 0.18). On the 8 tasks without a matching skill it opened none and was not worse.

Skills are not systematically verified against their cited sources. Health and first-aid content is not a substitute for professional advice; check the original source before relying on it.

## Set up yourself

Linux and macOS:

```sh
curl -fsSL https://raw.githubusercontent.com/Foreseas/Poneglyph/main/tools/install.py | python3
```

Windows (Command Prompt), if Python is installed as `py`:

```bat
curl -fsSL https://raw.githubusercontent.com/Foreseas/Poneglyph/main/tools/install.py -o "%TEMP%\poneglyph-install.py" && py "%TEMP%\poneglyph-install.py"
```

From a downloaded ZIP of the repository, on any system: `python tools/install.py` (Windows: `py tools\install.py`).

| Agent | Skill file written when this folder exists |
| --- | --- |
| Grok CLI | `~/.grok/skills/poneglyph/SKILL.md` |
| Claude Code | `~/.claude/skills/poneglyph/SKILL.md` |
| Cursor | `~/.cursor/skills/poneglyph/SKILL.md` |
| Gemini CLI | `~/.gemini/skills/poneglyph/SKILL.md` |
| Codex, and any agent that reads the shared folder | `~/.agents/skills/poneglyph/SKILL.md` (also when only `~/.codex` exists) |

As of June 18, 2026, Gemini CLI no longer serves individual Google accounts (free tier, Google AI Pro and Ultra). API key authentication and enterprise licenses continue to work, and Google points individual users to Antigravity CLI (`agy`). See [An important update: Transitioning Gemini CLI to Antigravity CLI](https://developers.googleblog.com/an-important-update-transitioning-gemini-cli-to-antigravity-cli/).

An agent counts as present when its folder exists. If none is found, the program is still installed and
the installer prints how to add the skill file for an agent with `--agent NAME`. If a
`poneglyph/SKILL.md` already exists and was not written by this installer, nothing is changed and the
installer names the file. Start a new agent session after installing.

The program lives in `~/.local/share/poneglyph` (Linux), `~/Library/Application Support/Poneglyph` (macOS)
or `%LOCALAPPDATA%\Poneglyph` (Windows). The skill file contains its full path, so `poneglyph` does not
have to be on `PATH`. `--ref BRANCH` installs another branch or tag, for example `--ref dev`
(`curl ... | python3 - --ref dev`).

### Update

Run the same install command again. It replaces the program and keeps the skill files. If an update fails,
the previous version keeps working. A skill file that you edited after installation is left as it is.

### Remove

```sh
~/.local/share/poneglyph/bin/poneglyph uninstall
```

On macOS use `~/"Library/Application Support/Poneglyph/bin/poneglyph" uninstall`, on Windows
`"%LOCALAPPDATA%\Poneglyph\bin\poneglyph.cmd" uninstall`, or run the installer with `--uninstall`.
Removal deletes only the files listed in the installer's manifest and the program folder. A listed skill
file that changed since installation is kept and reported, and folders are removed only when empty.
Your own source configuration in `~/.config/poneglyph` is kept.

### What was tested

Tested on Linux (Debian) with Python 3.13: installation from the checkout, from a ZIP and from the
downloaded script, update, interrupted update and removal. Also tested there: Grok CLI set up Poneglyph
from the sentence above, and new Grok CLI sessions then searched and
opened skills for ordinary tasks without being told to.

Claude Code 2.1.357, Codex CLI 0.180.0 and Gemini CLI 0.74.1 were checked on Linux, without login,
in a separate home folder with the skill file written by the installer:

- Claude Code lists `poneglyph` among its skills and slash commands in the init event of
  `claude -p "hi" --output-format stream-json --verbose`.
- Codex CLI lists `poneglyph` under "Available skills" in `codex debug prompt-input`.
- Gemini CLI lists `poneglyph` in `gemini skills list`.

With the skill file removed, none of the three lists it. With the earlier skill file whose header was
not valid YAML, all three still list it. Whether a session uses the skill was not tested for Claude Code
and Gemini CLI, because that needs a login.

The text of the skill file was rewritten around `poneglyph find` afterwards; the file format did not change.
On 2026-12-25 Codex CLI 0.179.0 got ten short tasks on Windows with the new file in the project folder,
without a word about Poneglyph in the task. In all seven tasks with a suitable skill, four about code and
three from everyday life, it ran `find` by itself. For a simple fact and a one-line edit it did not. Two of
the seven needed a second run, because the sandbox of the first run could not start the Microsoft Store
version of PowerShell.

What this does not show: the global `AGENTS.md` on that machine has a paragraph about Poneglyph. Since
version 0.176.0, [Codex CLI shows the model only the names of skills, not their descriptions](https://learn.chatgpt.com/docs/build-skills#skill-descriptions-in-codex-cli).
Without such a paragraph, Codex may not notice what the skill is for; that was not tested.

On GitHub's Windows, macOS and Ubuntu machines with Python 3.12, a CI job installs from the checkout into
a separate home folder whose path contains an umlaut, spaces and `&`, searches, opens a skill, installs
again and uninstalls, then checks that the home folder is the same as before. No AI agent runs in that job.

Cursor was not tested.

## Use it from an AI agent (MCP)

Poneglyph includes an MCP server that speaks stdio. Paste this block into any MCP host that starts
local stdio servers (the common `mcpServers` format):

```json
{
  "mcpServers": {
    "poneglyph": {
      "command": "poneglyph-mcp"
    }
  }
}
```

`poneglyph-mcp` is installed next to `poneglyph`. If your host cannot find it, put its absolute path in `command`
(`poneglyph setup --print-config` prints a block with exact paths).
Details: [MCP contract](docs/mcp-contract.md).

## Other ways to install

You need Python 3.10 or newer and git.

```sh
pipx install git+https://github.com/Foreseas/Poneglyph.git
# over SSH:  pipx install git+ssh://git@github.com/Foreseas/Poneglyph.git
# or with uv: uv tool install git+https://github.com/Foreseas/Poneglyph.git

poneglyph find "password hashing"
poneglyph search "password hashing"
poneglyph open library/store-and-verify-passwords
poneglyph categories --topics
```

`find` gives one answer, `search` prints ranked results with a key such as `library/store-and-verify-passwords`,
`open` prints the whole skill, and `categories --topics` shows what the library covers.

**Linux:** install pipx with your package manager, for example `sudo apt install pipx` on Debian/Ubuntu,
or use the uv line above. `pip install --user pipx` fails on current Debian/Ubuntu with
`externally-managed-environment`.

**Windows:** install Git for Windows, then run `py -m pip install --user pipx` and `py -m pipx ensurepath`,
and reopen the terminal before the `pipx install` line. To work on Poneglyph itself, see
[Development](docs/development.md#installing-from-a-checkout). Problems? See [Troubleshooting](docs/troubleshooting.md).

## Commands

| Command | What it does |
| --- | --- |
| `find TASK` | One answer for a task: opens the clear skill, offers up to three to choose from, or says that there is none (`--name-only`, `--json`, same filters as `search`; [details](docs/search.md#find-one-decision)). |
| `search QUERY` | Ranked hits for a query, each with its check label (filter with `--tag`, `--category`, `--in`, `--kind`; `--explain` shows how the query was read, the matched fields and why a hit counts; `--keys-only` prints one key per line); says "No matching skill found" when nothing fits. |
| `list` | All indexed entries (`--sort`, `--limit`, `--offset`, `--count`, `--keys-only`). |
| `open ID` | One entry in full, by its full key `<source>/<id>` (`--metadata`, `--toc`, repeatable `--section HEADING` for single or multi-section extraction with fuzzy `suggested_sections` and `available_sections` on miss; fuzzy `suggested_keys` on unknown key). |
| `categories` | Categories, `--topics` or `--tags` with entry counts (`--min-entries`, `--limit`, `--source`). |
| `tags` | List tags with entry counts (`--min-entries`, `--limit`, `--source`, `--category`, `--json`). |
| `update` | Rebuild the index and list what changed (`--check [--format text\|json\|github] [--json]` runs a read-only dry-run diff without writing). |
| `sources` | List, add, remove or validate (`sources check [--format text\|json\|github] [--json]`) index sources. |
| `serve` | Local web UI on http://127.0.0.1:8765/ (full-page TOC quick-focus links, repeatable `/skill/<key>?section=...` & `/api/entry/<key>?section=...` single/multi-section views with fuzzy suggestions, read-only `/categories`, `/tags`, and `/doctor` HTML pages, and JSON API including `/api/categories?source=`, `/api/tags`, and `/api/doctor`). |
| `validate` | Check skill packages against the strict library format. |
| `lint` | Score skills 0-100 and scan them for risky content (`--category`, `--rule`/`--ignore-rule`, `--list-rules` with rule categories, `--format text\|json\|sarif\|github`, [details](docs/lint.md)). |
| `lock` | Write a lockfile of content hashes for the sources, or check it for drift with `--check` ([details](docs/lockfile.md)). |
| `doctor` | Read-only check of runtime, sources, unified source integrity (overlapping roots, duplicate names, missing/unreadable paths, broken symlinks, unreadable `SKILL.md`, duplicate keys), index freshness and read-only diff counts (`added`/`modified`/`removed`, `metadata_drift`), lockfile, MCP and client setups (`--check NAME`, `--strict`, `--format text\|json\|github`, `--json`). |
| `skills list` | The MCP skill catalog as JSON (same payloads as the MCP tools); subcommands `list`, `search`, `open`, `validate`, `index`. |
| `mcp` | Run the MCP stdio server. |
| `tools export --format mcp` | Tool definitions for other runtimes (`--format` openai, anthropic, mcp or openapi). |
| `setup` | Register the MCP server with agent hosts (`--status [--json]` inspects client configs read-only). |
| `uninstall` | Remove an installation made by `tools/install.py`: its program folder and the skill files it wrote. |

Every command accepts `-h`. All options are listed in [Commands in detail](docs/development.md#commands-in-detail).

## AI in the browser

For chats that cannot run commands, `python3 tools/build_browser_skill.py` builds
`dist/claude/poneglyph-skill.zip` and `dist/gemini/poneglyph-skill.zip` using only the
Python standard library and committed files. The same input gives the same ZIP bytes;
the script checks upload limits and stops if one is broken. `--target` writes one
package; `--out-dir` sets the output folder.

The Claude package has a catalog of library skills by topic and the full text of
`verified` skills, small ones first, as long as they fit into 100 files. The Gemini package is self-contained: full text of all included
library skills and their reference files, with no web loading. `GEMINI_OMITTED` is
currently empty.

**Gemini app: the package does not work there at the moment.** In tests on 2026-12-24,
neither version was accepted: the earlier URL-catalog version was rejected in its
security scan, the self-contained version could not be saved (uploaded once), no reason
was given in either case, and attaching the earlier ZIP to a chat failed to unpack.

**Claude: untested.** Upload `dist/claude/poneglyph-skill.zip` via Plugins > Add >
"Upload plugin" (older sidebar: Customize > Skills > + > Create skill > "Upload a
skill") — skill upload, not chat attachment.

## Documentation

| Page | Contents |
| --- | --- |
| [Search and opening entries](docs/search.md) | `find`, check labels, how search works, query tips, opening entries, the web UI. |
| [Search quality](docs/search-v2-proof.md) | What was measured on held-out questions, and how far it carries. |
| [Sources](docs/sources.md) | Add your own skills and notes, source configuration, [state and files](docs/sources.md#state-and-files). |
| [Library format](docs/library-format.md) | The strict skill format used by the bundled library and MCP. |
| [Variants](docs/variants.md) | Variant metadata, signals and the `variants` search field. |
| [MCP contract](docs/mcp-contract.md) | Tools, results, errors, versioning, host integrations. |
| [Development](docs/development.md) | Tests, CI, layout, full command reference. |
| [Troubleshooting](docs/troubleshooting.md) | Common problems and fixes. |

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 Foreseas.
