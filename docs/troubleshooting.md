# Troubleshooting

[Back to the README](../README.md)

| Problem | Fix |
| --- | --- |
| `poneglyph: command not found` | Activate the virtual environment (`. .venv/bin/activate`, Windows `.venv\Scripts\activate`) or run `python -m poneglyph`. |
| `pip install .` fails without internet | pip needs the build backend `hatchling`. Install it once (`pip install hatchling`) and use `pip install --no-build-isolation .`, or run the checkout without installing (see [Running without installing](development.md#running-without-installing)). |
| `setup` says "no supported AI client detected" | Your MCP host is not one `setup` knows. Use `poneglyph setup --print-config` and paste the `generic` block into the host's configuration. |
| The MCP server no longer starts after an update | The entry names the folder of one version, as entries made with version 0.2.6 and older do. Run `poneglyph setup` once, or paste the block from `--print-config` again; the new entry stays valid. |
| An agent finds only few skills, or not the ones `poneglyph find` shows | Its MCP entry starts an older copy of Poneglyph. `poneglyph setup --status` names such entries, `poneglyph setup --dry-run` shows what `poneglyph setup` would change. |
| The MCP host shows no tools or cannot start the server | Use absolute paths from `--print-config`. Test by hand: `poneglyph skills find "password hashing"` prints the same JSON the tool returns, and `poneglyph-mcp` should wait for input instead of exiting. Errors go to stderr. |
| "No matching skill found" | Use 2-4 core terms, try English words, or browse with `poneglyph categories` and `poneglyph list`. No skill may exist for the task. |
| `open` says the name is ambiguous | Two sources contain the same id. Open one of the listed candidates by its full key `<source>/<id>`. |
| New or edited files do not show up | Reads rebuild the index on their own when files change; `poneglyph update` forces it and lists the changes. |
| Where is the index stored? | In `var/` of a checkout, in `state/` of the program folder for an installation by `tools/install.py`, else `$XDG_STATE_HOME/poneglyph` or `~/.local/state/poneglyph`. Override with `PONEGLYPH_VAR`. |
| The installer stops with "already exists and was not written by this installer" | A `poneglyph/SKILL.md` from another source is in that skill folder. Nothing was changed. Move or rename the named file, or install for other agents with `--agent NAME`, then run the installer again. |
| The installer says no supported agent folder was found | No `~/.agents`, `~/.claude`, `~/.grok`, `~/.cursor`, `~/.gemini` or `~/.codex` folder exists. The program is installed. Add the skill file with `python3 <program folder>/install.py --agent NAME`. |
| The installer or `uninstall` stops with "run the same command again" | A file or folder could not be written or removed. The message names it: it is read-only, belongs to another user, or a program uses it. Fix that and repeat the command; it finishes what is left. |
| The installer says the program folder was not created by this installer | The folder already holds a name that the installer needs, such as `bin` or `versions`. Move that away, or choose another folder with `PONEGLYPH_HOME`. Other files in the folder are no problem: they stay as they are, also after `uninstall`. |
| `uninstall` says this poneglyph was not installed by `tools/install.py` | Remove it with the tool that installed it: `pipx uninstall poneglyph`, `uv tool uninstall poneglyph` or `pip uninstall poneglyph`. |
| An agent does not use Poneglyph after installation | Start a new session. Check that `poneglyph/SKILL.md` exists in the agent's skill folder (see [Install](install.md#install)). Codex shows its model only the names of skills: add the line that the installer prints to `~/.codex/AGENTS.md`. |
| Codex says "MCP tool call requires approval" for `skill_find` | An older Poneglyph does not tell Codex that its tools only read. Update it and start a new session. |
| `serve` says the port is in use | Another program, or a second `poneglyph serve`, already uses it. Choose another one with `--port`, or let the system choose with `--port 0`. |
| The web UI answers "only answers requests addressed to this computer" | Open it as `http://127.0.0.1:<port>/` or `http://localhost:<port>/`. Other names are refused, so that a web page cannot read your skills and notes through a name that points to your computer. |
| `pipx: command not found` or `poneglyph` is not found after `pipx install` | Run `pipx ensurepath` (Windows: `py -m pipx ensurepath`) and reopen the terminal. |
| `pipx install git+https://...` fails | Check that git is installed and that GitHub is reachable, or use `git+ssh://git@github.com/Foreseas/Poneglyph.git`. |
