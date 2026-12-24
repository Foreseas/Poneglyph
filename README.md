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
does not change any configuration file.

Example search and read:

```console
$ poneglyph search "password hashing" --limit 3
3 results for "password hashing" (1172 entries indexed)
 1. library/store-and-verify-passwords  [library · skill · score 792]
    Use this when designing sign-up or login, choosing or tuning a password hash (Argon2id, scrypt, bcrypt, PBKDF…
    > # Store and verify passwords
 2. library/secure-password-reset-and-account-recovery  [library · skill · score 787]
    Design, review or hunt bugs in forgot-password, password reset links and codes, email change and account reco…
    > # Secure password reset and account recovery
 3. library/rotate-secrets-without-downtime  [library · skill · score 482] (weak match)
    Rotate shared secrets, API keys, DB passwords, and signing keys with overlapping validity so consumers never …
    > Use when a **shared secret, API key, database password, HMAC secret, or
Read one with: poneglyph open library/store-and-verify-passwords

$ poneglyph open library/store-and-verify-passwords --raw
---
name: store-and-verify-passwords
...
# Store and verify passwords
...
```

## Why

- **Better answers with a matching skill.** In a second blind A/B test with 38 software-engineering
  tasks, an agent with the skill browser won 22 tasks against the same agent without it (13 losses,
  3 ties; mean score 18.1 vs. 17.7 out of 20), and on the 8 tasks without a matching skill it opened
  no skill and was not worse.
- **1,172 general skills included.** Security, APIs, distributed systems, data, testing and front end,
  plus your own folders of skills and notes.
- **Nothing to run but Python.** Pure standard library: no runtime dependencies, no network calls
  and no model calls at search time.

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
not valid YAML, all three still list it. Whether a session uses the skill was not tested for these
three, because that needs a login.

On GitHub's Windows, macOS and Ubuntu machines with Python 3.12, a CI job installs from the checkout into
a separate home folder whose path contains an umlaut, spaces and `&`, searches, opens a skill, installs
again and uninstalls, then checks that the home folder is the same as before. No AI agent runs in that job.

Cursor was not tested.

## AI in the browser

For AI chats that cannot run commands, such as Claude in the browser or the Gemini app,
`tools/build_browser_skill.py` builds one skill package, `poneglyph-skill.zip`:

```sh
python3 tools/build_browser_skill.py            # writes dist/claude/ and dist/gemini/
python3 tools/build_browser_skill.py --target gemini --out-dir /tmp/pkg
```

Claude and the Gemini app want different ZIP layouts, and the two packages have different
content. `--target claude` puts the files in one top folder `poneglyph/`, `--target gemini`
puts `SKILL.md` at the ZIP root. Without `--target` the script writes both. It uses only
Python's standard library and only files committed to git. The same input gives the same ZIP
bytes. The script checks the result against the upload limits and stops with an error if one
is broken.

**Claude package** (`dist/claude/poneglyph-skill.zip`): a `SKILL.md` with short instructions,
a catalog of all library skills split by topic (name, short description, status and the full
raw URL of each skill; a skill can be in two topics), an index with one line per topic, a list
of all skill names by topic, the full text of the skills marked `verified`, and the MIT license
as `LICENSE.md`.

**Gemini package** (`dist/gemini/poneglyph-skill.zip`): self-contained. It holds a `SKILL.md`
with short instructions, an overview `index.md`, index parts that list every included skill
in alphabetical order with its status and the file and heading of its full text, topic files
under `skills/` with the full text of each included skill and of its reference files, and the
MIT license as `LICENSE.md`. Several skills share one topic file. The skill texts, their
frontmatter and the reference files are copied unchanged from the library; the package only
adds headings, status lines and markers around them. Nothing in the generated parts tells the
reader to load anything from the web; links inside the skill texts stay as they are, as
evidence. Relative links in a skill to its reference files are not separate files in the
package; the note at each skill says where the text of those files is.

Skills left out of the Gemini package are listed in `GEMINI_OMITTED` in
`tools/build_browser_skill.py`, each with a short reason, and named with that reason in
`SKILL.md` and `index.md` of the package. At the moment the list is empty, so the Gemini
package holds every library skill.

**Gemini app: the package does not work there at the moment.** In tests on 2026-12-24 the Gemini app
accepted neither version of the package. It rejected the earlier version, which listed raw URLs
for the skill texts, in its security scan. It could not save the self-contained version, which
was uploaded once. The app gave no reason in either case, so the cause is unknown. Attaching the
earlier ZIP to a chat did not help either: in one test Gemini could not unpack it and answered
without the catalog.

**Claude: untested.** To try it, upload `dist/claude/poneglyph-skill.zip`: "Plugins" in the sidebar >
Add > "Upload plugin". In the older sidebar the path is Customize > Skills > + > Create skill >
"Upload a skill". Use the skill upload, not a chat attachment.

## Other ways to install

You need Python 3.10 or newer and git.

```sh
pipx install git+https://github.com/Foreseas/Poneglyph.git
# over SSH:  pipx install git+ssh://git@github.com/Foreseas/Poneglyph.git
# or with uv: uv tool install git+https://github.com/Foreseas/Poneglyph.git

poneglyph search "password hashing"
poneglyph open library/store-and-verify-passwords
poneglyph categories
```

`search` prints ranked results with a key such as `library/store-and-verify-passwords`,
`open` prints the whole skill, and `categories` shows what is in the index.

**Linux:** install pipx with your package manager, for example `sudo apt install pipx` on Debian/Ubuntu,
or use the uv line above. `pip install --user pipx` fails on current Debian/Ubuntu with
`externally-managed-environment`.

**Windows:** install Git for Windows, then run `py -m pip install --user pipx` and `py -m pipx ensurepath`,
and reopen the terminal before the `pipx install` line. To work on Poneglyph itself, see
[Development](docs/development.md#installing-from-a-checkout). Problems? See [Troubleshooting](docs/troubleshooting.md).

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

## Commands

| Command | What it does |
| --- | --- |
| `search QUERY` | Ranked hits for a query (filter with `--tag`, `--category`, `--in`, `--kind`; `--explain` shows term expansions, matched fields, field-evidence tie-break metadata and gate decisions; `--keys-only` prints one key per line); says "No matching skill found" when nothing fits. |
| `list` | All indexed entries (`--sort`, `--limit`, `--offset`, `--count`, `--keys-only`). |
| `open ID` | One entry in full, by its full key `<source>/<id>` (`--metadata`, `--toc`, repeatable `--section HEADING` for single or multi-section extraction with fuzzy `suggested_sections` and `available_sections` on miss; fuzzy `suggested_keys` on unknown key). |
| `categories` | Categories (or `--tags`) with entry counts (`--min-entries`, `--limit`, `--source`). |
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

## Documentation

| Page | Contents |
| --- | --- |
| [Search and opening entries](docs/search.md) | How search works, query tips, opening entries, the web UI. |
| [Sources](docs/sources.md) | Add your own skills and notes, source configuration, [state and files](docs/sources.md#state-and-files). |
| [Library format](docs/library-format.md) | The strict skill format used by the bundled library and MCP. |
| [Variants](docs/variants.md) | Variant metadata, signals and the `variants` search field. |
| [MCP contract](docs/mcp-contract.md) | Tools, results, errors, versioning, host integrations. |
| [Development](docs/development.md) | Tests, CI, layout, full command reference. |
| [Troubleshooting](docs/troubleshooting.md) | Common problems and fixes. |

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 Foreseas.
