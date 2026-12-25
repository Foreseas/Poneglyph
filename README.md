# Poneglyph

A shared skill browser for AI agents.

[![CI](https://github.com/Foreseas/Poneglyph/actions/workflows/ci.yml/badge.svg)](https://github.com/Foreseas/Poneglyph/actions/workflows/ci.yml) ![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue) ![License: MIT](https://img.shields.io/badge/license-MIT-green)

A *skill* is a Markdown file (`SKILL.md`) with step-by-step guidance for one kind of task, for
example "store passwords safely" or "add retries with backoff". Poneglyph lets an agent (or you)
find the right skill for a task and read it, through a command line, a small local web UI, or
MCP tools.

## Set up with one sentence

Copy this sentence to your AI agent:

> Set up Poneglyph from https://github.com/Foreseas/Poneglyph

The agent runs the installer below. It puts the program in its own folder and writes one skill file
`poneglyph/SKILL.md` into the skill folder of each AI agent it finds on your computer, so later sessions
know how to search and open skills. It needs Python 3.10 or newer, but no pip, pipx, uv or git, and it
does not change any configuration file or permission. Two things it only prints, for you to add if you like: the two rules that
let Claude Code run `poneglyph find` and `poneglyph open` without asking each time, and for Codex one line for `~/.codex/AGENTS.md`,
because Codex shows its model the names of skills but not what they are for.

Then the agent searches when a task calls for it, chooses from a short list and reads the skill:

```console
$ poneglyph find "csv export excel"
8 of 1182 skills for "csv export excel", best match first. Choose by the text, not by the place in the list:
- export-csv-safely  (tested, helped)
  When generating CSV or spreadsheet exports from user-controlled data, especially files opened in Excel, LibreOffice ...
- prevent-csv-formula-injection-when-exporting-user-generated-data
  When a web app or reporting tool exports user-supplied strings (names, comments, support tickets, addresses) to ...
...
Read the one that fits: poneglyph open NAME
If none fits, search once more with other English words, or go on without a skill.

$ poneglyph open export-csv-safely
[poneglyph] library/export-csv-safely · skill · library · .../skill_library/export-csv-safely/SKILL.md
[poneglyph] tested on 1 question: 20/20 with it, 14/20 without

# Export CSV safely
...
```

**The program searches, the agent chooses.** A search sees a few words, the agent knows the whole task. So Poneglyph does not guess
which skill is meant: it only has to bring the right one into the list. When nothing matches well, the first line says so.
`search` prints ranked hits with more details. Queries can be English or German; English works best.

## Why

- **1,182 general skills.** Security, APIs, distributed systems, data, testing, front end and Roblox games, but also household, garden,
  health, travel, money and office work, plus your own folders of skills and notes. `poneglyph categories --topics` shows what is there.
- **It says when a skill was checked, and how.** 61 skills were compared with the sources they cite, 42 more in part. 244 others
  were tried in a blind test with one question each: 116 gave a better answer, 128 did not. These skills carry a short label. The other
  835 have none, because neither was done for them so far.
- **The right skill is in the list.** For 98 % of 540 held-out questions, the right skill was among the eight shown. For 92 % of 97 questions
  without a skill, the list said that nothing matches well ([what was measured, and how far it carries](docs/search-v2-proof.md)).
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
`poneglyph/SKILL.md` already exists that Poneglyph did not write, or that was edited after `poneglyph setup` wrote it,
nothing is changed and the installer names the file. Start a new agent session after installing.

The program lives in `~/.local/share/poneglyph` (Linux), `~/Library/Application Support/Poneglyph` (macOS)
or `%LOCALAPPDATA%\Poneglyph` (Windows). The skill file contains its full path, so `poneglyph` does not
have to be on `PATH`. `--ref BRANCH` installs another branch or tag, for example `--ref dev`
(`curl ... | python3 - --ref dev`).

### Update

Run the same install command again. It replaces the program and keeps the skill files. If an update fails,
the previous version keeps working. A skill file that you edited after installation is left as it is.
An agent that is running during the update keeps the version it started with; its next start uses the new one.

### Remove

```sh
~/.local/share/poneglyph/bin/poneglyph uninstall
```

On macOS use `~/"Library/Application Support/Poneglyph/bin/poneglyph" uninstall`, on Windows
`"%LOCALAPPDATA%\Poneglyph\bin\poneglyph.cmd" uninstall`, or run the installer with `--uninstall`.
Removal deletes only the skill files listed in the installer's manifest and what the installer put into the program
folder. A listed skill file that changed since installation is kept and reported, other files in the program folder
stay, and folders are removed only when empty.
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
On 2026-12-25 Codex CLI 0.179.0 (model gpt-6.3-astra) worked with the new file on Windows. The tasks did not mention Poneglyph:

- **It searches by itself.** In all six tasks with a suitable skill, three about code and three from everyday life, it searched with a
  few English key words and read a skill that fits. For a poem it searched twice, saw nothing suitable and wrote it without a skill; for
  the translation of one sentence it did not search. Ten tasks with an earlier wording of the file went the same way (seven of seven).
- **The agent chooses, not the ranking.** In three of the six tasks, the skill it read was not the first in the list.
- **It chooses well.** In two more sessions it had to name the skill for 100 practice questions, or none, using only `poneglyph find`. For all
  70 with a suitable skill it named a right one (68 times the expected skill, twice another one for the same task), and for 29 of the 30
  others none. For "roblox leaderboard script" it named the skill for Luau scripts, which is newer than the question set.

What this does not show: it was one agent with one model, and the global `AGENTS.md` on that machine has a paragraph about Poneglyph. Since
version 0.176.0, [Codex CLI shows the model only the names of skills, not their descriptions](https://learn.chatgpt.com/docs/build-skills#skill-descriptions-in-codex-cli).
Without such a paragraph, Codex may not notice what the skill is for; that was not tested. This is why the installer prints a line to add.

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

`poneglyph-mcp` is installed next to `poneglyph`. If your host cannot find it, use the block with exact paths that
`poneglyph setup --print-config` prints; it stays valid when the program is updated. The agent gets `skill_find` (a short list to choose
from) and `skill_open` (the whole skill), and `skill_search` and `skill_list` for more details. Details: [MCP contract](docs/mcp-contract.md).

If an older copy of Poneglyph is already registered as MCP server, the installer says so and leaves it as it is;
`poneglyph setup --dry-run` shows what `poneglyph setup` would change.

## Other ways to install

You need Python 3.10 or newer and git.

```sh
pipx install git+https://github.com/Foreseas/Poneglyph.git
# over SSH:  pipx install git+ssh://git@github.com/Foreseas/Poneglyph.git
# or with uv: uv tool install git+https://github.com/Foreseas/Poneglyph.git

poneglyph find "password hashing"
poneglyph open store-and-verify-passwords
poneglyph search "password hashing"
poneglyph categories --topics
```

`find` prints a short list to choose from, `open` the whole skill, `search` ranked results with more details, and
`categories --topics` shows what the library covers.

**Linux:** install pipx with your package manager, for example `sudo apt install pipx` on Debian/Ubuntu,
or use the uv line above. `pip install --user pipx` fails on current Debian/Ubuntu with
`externally-managed-environment`.

**Windows:** install Git for Windows, then run `py -m pip install --user pipx` and `py -m pipx ensurepath`,
and reopen the terminal before the `pipx install` line. To work on Poneglyph itself, see
[Development](docs/development.md#installing-from-a-checkout). Problems? See [Troubleshooting](docs/troubleshooting.md).

## Commands

| Command | What it does |
| --- | --- |
| `find WORDS` | A short list to choose from: up to eight skills with one or two sentences each, best match first; says when nothing matches well (`--limit`, `--json`, same filters as `search`; [details](docs/search.md#find-a-short-list-to-choose-from)). |
| `search QUERY` | Ranked hits for a query, with the check label of a skill that was checked (filter with `--tag`, `--category`, `--in`, `--kind`; `--explain` shows how the query was read, the matched fields and why a hit counts; `--keys-only` prints one key per line); says "No matching skill found" when nothing fits. |
| `list` | All indexed entries (`--sort`, `--limit`, `--offset`, `--count`, `--keys-only`). |
| `open NAME` | The text of one entry, by its name or its full key `<source>/<id>`, and with `--file` one of its further files (`--raw` prints the file with its metadata, `--metadata`, `--toc`, repeatable `--section HEADING` for single or multi-section extraction with fuzzy `suggested_sections` and `available_sections` on miss; fuzzy `suggested_keys` on unknown key). |
| `categories` | Categories, `--topics` or `--tags` with entry counts (`--min-entries`, `--limit`, `--source`). |
| `tags` | List tags with entry counts (`--min-entries`, `--limit`, `--source`, `--category`, `--json`). |
| `update` | Rebuild the index and list what changed (`--check [--format text\|json\|github] [--json]` runs a read-only dry-run diff without writing). |
| `sources` | List, add, remove or validate (`sources check [--format text\|json\|github] [--json]`) index sources. |
| `serve` | Local web UI on http://127.0.0.1:8765/ (full-page TOC quick-focus links, repeatable `/skill/<key>?section=...` & `/api/entry/<key>?section=...` single/multi-section views with fuzzy suggestions, read-only `/categories`, `/tags`, and `/doctor` HTML pages, and JSON API including `/api/categories?source=`, `/api/tags`, and `/api/doctor`). |
| `validate` | Check skill packages against the strict library format. |
| `lint` | Score skills 0-100 and scan them for risky content (`--category`, `--rule`/`--ignore-rule`, `--list-rules` with rule categories, `--format text\|json\|sarif\|github`, [details](docs/lint.md)). |
| `lock` | Write a lockfile of content hashes for the sources, or check it for drift with `--check` ([details](docs/lockfile.md)). |
| `doctor` | Read-only check of runtime, sources, unified source integrity (overlapping roots, duplicate names, missing/unreadable paths, broken symlinks, unreadable `SKILL.md`, duplicate keys), index freshness and read-only diff counts (`added`/`modified`/`removed`, `metadata_drift`), lockfile, MCP and client setups (`--check NAME`, `--strict`, `--format text\|json\|github`, `--json`). |
| `skills list` | The MCP skill catalog as JSON (same payloads as the MCP tools); subcommands `find`, `list`, `search`, `open`, `validate`, `index`. |
| `mcp` | Run the MCP stdio server. |
| `tools export --format mcp` | Tool definitions for other runtimes (`--format` openai, anthropic, mcp or openapi). |
| `setup` | Register the MCP server with agent hosts (`--dry-run` only shows the changes, `--status [--json]` inspects client configs read-only). |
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
