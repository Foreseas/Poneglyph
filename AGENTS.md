# AGENTS.md

## Project notes

- Tests: python -m pytest -q
- Run the repository state with PYTHONPATH=src (otherwise Python may load an older installed copy of Poneglyph):
  - Bash: PYTHONPATH=src python -m poneglyph skills search "website design"
  - PowerShell: $env:PYTHONPATH = "src"; python -m poneglyph skills search "website design"
  - cmd.exe: set PYTHONPATH=src, then python -m poneglyph skills search "website design"
- Work happens on branch dev, then merges into main.
- Site-specific sources and word lists live in the user config (see README, "Sources"), never in the repository.
