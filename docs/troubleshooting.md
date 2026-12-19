# Troubleshooting

[Back to the README](../README.md)

| Problem | Fix |
| --- | --- |
| `poneglyph: command not found` | Activate the virtual environment (`. .venv/bin/activate`, Windows `.venv\Scripts\activate`) or run `python -m poneglyph`. |
| `pip install .` fails without internet | pip needs the build backend `hatchling`. Install it once (`pip install hatchling`) and use `pip install --no-build-isolation .`, or run the checkout without installing (see [Running without installing](development.md#running-without-installing)). |
| `setup` says "no supported AI client detected" | Your MCP host is not one `setup` knows. Use `poneglyph setup --print-config` and paste the `generic` block into the host's configuration. |
| The MCP host shows no tools or cannot start the server | Use absolute paths from `--print-config`. Test by hand: `poneglyph skills search "password hashing"` prints the same JSON the tool returns, and `poneglyph-mcp` should wait for input instead of exiting. Errors go to stderr. |
| "No matching skill found" | Use 2-4 core terms, try English words, or browse with `poneglyph categories` and `poneglyph list`. No skill may exist for the task. |
| `open` says the name is ambiguous | Two sources contain the same id. Open one of the listed candidates by its full key `<source>/<id>`. |
| New or edited files do not show up | Reads rebuild the index on their own when files change; `poneglyph update` forces it and lists the changes. |
| Where is the index stored? | In `var/` of a checkout, else `$XDG_STATE_HOME/poneglyph` or `~/.local/state/poneglyph`. Override with `PONEGLYPH_VAR`. |
| `pipx: command not found` or `poneglyph` is not found after `pipx install` | Run `pipx ensurepath` (Windows: `py -m pipx ensurepath`) and reopen the terminal. |
| `pipx install git+https://...` fails | Check that git is installed and that GitHub is reachable, or use `git+ssh://git@github.com/Foreseas/Poneglyph.git`. |
