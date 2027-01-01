# Installing, updating, removing

[Back to the README](../README.md)

## Install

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

The installer does not change any configuration file or permission. Two things it only prints, for you to add if you like: the two
rules that let Claude Code run `poneglyph find` and `poneglyph open` without asking each time, and one line for `~/.codex/AGENTS.md`,
because Codex shows its model the names of skills but not what they are for.

## Update

Run the same install command again. It replaces the program and keeps the skill files. If an update fails,
the previous version keeps working. A skill file that you edited after installation is left as it is.
An agent that is running during the update keeps the version it started with; its next start uses the new one.

## Remove

```sh
~/.local/share/poneglyph/bin/poneglyph uninstall
```

On macOS use `~/"Library/Application Support/Poneglyph/bin/poneglyph" uninstall`, on Windows
`"%LOCALAPPDATA%\Poneglyph\bin\poneglyph.cmd" uninstall`, or run the installer with `--uninstall`.
Removal deletes only the skill files listed in the installer's manifest and what the installer put into the program
folder. A listed skill file that changed since installation is kept and reported, other files in the program folder
stay, and folders are removed only when empty.
Your own source configuration in `~/.config/poneglyph` is kept.

If you installed into another folder with `PONEGLYPH_HOME`, use the `poneglyph` in the `bin` folder there. It removes only its own
installation, and the variable does not have to be set any more. The same goes for updates with the `install.py` in that folder.

## MCP server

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
from) and `skill_open` (the whole skill), and `skill_search` and `skill_list` for more details. Details: [MCP contract](mcp-contract.md).

If an older copy of Poneglyph is already registered as MCP server, the installer says so and leaves it as it is;
`poneglyph setup --dry-run` shows what `poneglyph setup` would change.

## With pipx or uv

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
[Development](development.md#installing-from-a-checkout). Problems? See [Troubleshooting](troubleshooting.md).

## AI in the browser

For chats that cannot run commands, `python3 tools/build_browser_skill.py` builds
`dist/claude/poneglyph-skill.zip` and `dist/gemini/poneglyph-skill.zip` using only the
Python standard library and committed files. The same input gives the same ZIP bytes;
the script checks upload limits and stops if one is broken. `--target` writes one
package; `--out-dir` sets the output folder.

The Claude package has a catalog of library skills by topic and the full text of
`verified` skills, small ones first, as long as they fit into 100 files. The Gemini package is self-contained: full text of all included
library skills and their reference files, with no web loading. `GEMINI_OMITTED` names
the three skills that ship scripts and pictures (`model-roblox-characters`, `model-roblox-set-pieces`,
`measure-3d-model-references`): a text package cannot hold those files.

**Gemini app: the package does not work there at the moment.** In tests on 2026-12-24,
neither version was accepted: the earlier URL-catalog version was rejected in its
security scan, the self-contained version could not be saved (uploaded once), no reason
was given in either case, and attaching the earlier ZIP to a chat failed to unpack.

**Claude: untested.** Upload `dist/claude/poneglyph-skill.zip` via Plugins > Add >
"Upload plugin" (older sidebar: Customize > Skills > + > Create skill > "Upload a
skill") — skill upload, not chat attachment.
