# Development

[Back to the README](../README.md)

## Installing from a checkout

```sh
git clone https://github.com/Foreseas/Poneglyph.git
cd Poneglyph
python3 -m venv .venv
. .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install .
```

Use `pip install -e .` to work on the code. The package ships the bundled skills with all their files
(`references/`, scripts and so on) in both the wheel and the sdist; `tests/test_packaging.py` checks this.

## The installer script

`tools/install.py` installs Poneglyph without pip: it copies `src/poneglyph` into a version folder
inside its own program folder, creates a virtual environment there without pip (`venv --without-pip`),
and writes launchers and one `poneglyph/SKILL.md` per detected agent skill folder. It keeps a manifest
of the files and folders it created. In the program folder it touches only the names in `OWN_NAMES`. `src/poneglyph/installer.py` is an identical copy that
`poneglyph uninstall` uses; `tests/test_installer.py` checks that both files are the same.
Run installer tests only with a temporary `HOME`.

## Running without installing

Without installing, a checkout also runs directly: `bin/poneglyph ...` on Linux and macOS, or
`python -m poneglyph ...` with `src` on `PYTHONPATH` on any platform.

## Tests and CI

```sh
python3 -m pytest -q                       # from the repository root
PYTHONPATH=src python3 -m poneglyph search "website design"
```

The same suite also runs with `python -m unittest discover -s tests`.

`tests/test_fresh_install.py` installs the project the way a new user does: a fresh `git clone`
of the checkout into a temporary directory, a new virtual environment, `pip install`, a first
`search` and `open`, `setup --print-config`, and an MCP handshake (`initialize`, `tools/list`,
one `skill_search` call) through the official `mcp` Python client SDK using the printed
configuration. It needs git and network access, so it runs only when `CI` is set (as on GitHub
Actions) or with `PONEGLYPH_FRESH_INSTALL=1`; `PONEGLYPH_SKIP_FRESH_INSTALL=1` skips it.

CI runs that `unittest discover` command on Windows for Python 3.10.11
(.github/workflows/ci.yml). That is the newest 3.10 with a Windows build, the
floor of `requires-python`, so a green run means the documented command works
there.

The interpreter is pinned to an exact patch release because the Windows builds in
the setup-python release feed change over time, so a loose spec such as `3.10`
starts resolving to a different patch as the feed changes. The page
[windows-python-builds.md](windows-python-builds.md) records which
builds exist, how the numbers above were measured, and what to check before
bumping the CI interpreter.

Pure standard library at runtime, Python 3.10+. Tests that pin compatibility:

- `tests/test_mcp_contract.py`: the MCP contract (the three tools of 0.2 as they were in 0.2.3, and `skill_find`).
- `tests/test_mcp_compat.py`: complete tool results compared with
  `tests/fixtures/mcp_compat/golden.json`, captured from the 0.2.3 engine by
  `tools/capture_mcp_golden.py` (run that script with the old engine on `PYTHONPATH` to
  re-capture).
- `tests/test_entrypoints.py`: the stdio launches MCP hosts use (`python -m poneglyph.mcp`,
  `python -I _mcp_bootstrap.py`) and the `bin/` wrappers.
- `tests/test_search_ranking.py`: ranking of the bundled library.
- `tests/test_lint.py`: also that `poneglyph lint` finds nothing in the bundled library.
- `tests/test_search_eval_thresholds.py`: floors for the question sets, run by the CI job "search quality"
  (`PONEGLYPH_EVAL=1 python -m pytest tests/test_search_eval_thresholds.py`, about a minute).

Layout: `search.py` (the 0.2 ranker that orders MCP hits), `index_search.py` (the ranker of the command line and the web UI)
with `english.py`, `german.py` and `everyday.py` (word forms, everyday words) and `data/` (search phrases, translations, skills for
the same task), `find.py` (length and wording of the short list that agents choose from), `trust.py` (check labels), `topics.py` (the topic table),
`frontmatter.py` (strict and tolerant parsing),
`library.py` (strict catalog behind MCP), `sources.py` and `index.py` (source index),
`web.py` (web UI), `cli.py`, `mcp/` (JSON-RPC server and tools), `setup/` (host
registration). `skills.py` re-exports `library` for code that imports the 0.2 path.

## Changing the search

1. Try the change on the practice sets: `tools/eval_search.py SET.jsonl`, with `--find` and `--negatives`
   ([question sets](../tests/fixtures/search_eval/README.md)). Read their misses, they are there for that.
2. What counts for agents is whether the right skill is in the list of eight, not whether it is first: they search with English key words
   and choose by the description. For them a clear description helps more than any word list. **A new skill needs no entry in a word list.**
3. The word lists help people who search in German or in everyday words. If such a question misses its skill, the phrase belongs into
   `data/synonyms-en.json` or `data/synonyms-de.json`, a missing translation into a `glossary*.json`, two skills for the same task into
   `data/overlaps.json`. Change the ranker only when the reason is general.
4. After a change to the ranker run `tools/calibrate_match.py` (about three minutes). It prints the numbers of the match strength fitted to the
   practice sets, next to the current ones, and what each threshold lets through.
5. Run the quality gate. Never look at single questions of a held-out set; a set that was looked at is a practice set from then on.

## Commands in detail

| Command | What it does |
| --- | --- |
| `find WORDS [--limit N] [--category C] [--tag T] [--in SOURCE] [--kind K] [--json]` | A short list to choose from: up to eight skills (`--limit`, 1 to 20) with name, check label if there is one and one or two sentences, best match first. The first line says when nothing matches well. Exit code 0, also when nothing matches; 2 for wrong options or a query without a word. See [Find](search.md#find-a-short-list-to-choose-from). |
| `search QUERY [--limit N] [--offset N] [--category C] [--tag T] [--in SOURCE] [--kind K] [--context TEXT] [--context-file FILE] [--explain] [--keys-only] [--json]` | Ranked hits with source, score, description and a matching line; `--tag` is repeatable and case-insensitive; `--context` and `--context-file` add project context for [variant](variants.md) picks; `--explain` prints how each query term was read (everyday word, translation, typo repair), the matched fields and the match strength behind the gate decision; `--keys-only` prints one `<source>/<id>` key per line for shell pipelines. When nothing matches it prints "No matching skill found for ..." (exit code 0; with --json an empty "results" list and a "message"). |
| `list [--category C] [--tag T] [--in SOURCE] [--kind K] [--sort key\|title\|source\|kind] [--limit N] [--offset N] [--count] [--keys-only] [--json]` | All entries (filtered, sorted, limited, counted with `--count`, or printed as one `<source>/<id>` key per line with `--keys-only`). `--tag` is repeatable and case-insensitive. |
| `open ID [--raw] [--file PATH] [--metadata] [--toc] [--section HEADING ...] [--json]` | One entry, read live from disk, a skill without the metadata at the top of its file (`--raw` prints the file as it is); the header lines name the check label and the other files of the skill, and `--file PATH` prints one of those files (`--metadata` prints structured metadata without the body; `--toc` lists Markdown ATX headings outside fenced code blocks; repeatable `--section HEADING` extracts one or more sections in requested order by case-insensitive exact or substring match—returning `sections` in `--json` for multi-section calls—and exits 1 with fuzzy `suggested_sections` and `available_sections` if any requested section is missing). `ID` is the full key `<source>/<id>`; a bare id works only when it names one entry (exit code 2 with the candidates otherwise; unknown keys return fuzzy `suggested_keys` in `--json` and a `did you mean:` hint on stderr). |
| `categories [--topics] [--tags] [--source S] [--min-entries N] [--limit N] [--json]` | Categories, topics with a description (`--topics`) or tags with entry counts and sources, optionally filtered by `--source S` and `--min-entries N` and capped with `--limit N`. |
| `tags [--min-entries N] [--limit N] [--source S] [--category C] [--json]` | Read-only tag entry counts (parity with Web `/api/tags`), optionally filtered by `--source`, `--category`, `--min-entries N`, and capped with `--limit N`. |
| `update [--pull] [--check] [--format text\|json\|github] [--json]` | Rebuild the index and print per-source counts plus added/removed/changed entries. `--pull` runs `git pull --ff-only` on the install first when it has an upstream. `--check` compares a fresh scan against the stored index without writing to disk (exits 0 when up to date, 1 on drift or a missing/corrupt index; `--format github` emits GitHub Actions annotations and requires `--check`). |
| `sources [list] [--json] / sources check [--format text\|json\|github] [--json] / sources add DIR [--name N] [--kind K] [--category C] [--pattern GLOB] [--json] / sources remove NAME [--json]` | Show, validate read-only (`check`: missing directories, unreadable paths, overlapping roots, broken symlinks, duplicate names; exit 1 on issues; `--format github` emits GitHub Actions annotations), or manage index sources. |
| `serve [--port 8765]` | Local read-only web UI on 127.0.0.1 (full-page TOC quick-focus links, repeatable `/skill/<key>[?section=<heading>...]` focused single/multi-section views, `/api/entry/<key>[?metadata=1\|toc=1\|section=<heading>...]` JSON with `sections` + combined `content` for multi-section calls and `suggested_sections`/`available_sections` on 404, fuzzy `suggested_keys` on unknown-entry 404 JSON/HTML, `/api/categories[?source=S&min_entries=N&limit=N]`, `/api/tags[?source=S&category=C&min_entries=N&limit=N]`, read-only `/categories` and `/tags` HTML explorers, and read-only `/doctor` HTML status page + `/api/doctor[?check=NAME&strict=1]`). |
| `new ID [--dir PATH] [--description TEXT] [--force]` | Scaffold `<dir>/<id>/SKILL.md` in the strict library format (default `--dir`: current working directory). Invalid ids exit 2. An existing package is refused unless `--force`, which rewrites only `SKILL.md`. |
| `validate [--root DIR]` | Strict format check of skill packages (default: the bundled library). |
| `lint [PATH ...] [--strict] [--min-score N] [--summary-only] [--category CAT] [--rule CODE] [--ignore-rule CODE] [--discovery] [--list-rules] [--format text\|json\|sarif\|github] [--json]` | Lint skills for structure, 0–100 score and security patterns. `--category` (`metadata`, `structure`, `security`, `variant`, `discovery`), `--rule` and `--ignore-rule` are repeatable and validate known categories/rule codes; `--min-score N` fails with exit code 1 if any skill scores below `N`; `--summary-only` prints only aggregate counts; `--discovery` runs each skill's `example-task` through the `find` ranker and warns (`discovery-top3`) when the skill is not in the top 3 (`--rule discovery-top3` or `--category discovery` also enables that check); `--list-rules` prints the rule catalog (with `category` metadata: `metadata`, `structure`, `security`, `variant`, `discovery`, filterable with `--category` / `--rule` / `--ignore-rule`) without needing a path; `--format sarif` emits SARIF 2.1.0 JSON with `properties.category` on each rule; `--format github` emits percent-escaped GitHub Actions annotations. |
| `lock [--out FILE] [--check] [--json]` | Write a lockfile of content hashes for configured sources, or verify against it (`--check`, exit 1 on drift with added/removed/changed keys and short hash prefixes). |
| `doctor [--check NAME] [--strict] [--format text\|json\|github] [--json]` | Read-only check of Python runtime, configured sources, unified source integrity (overlapping roots, duplicate source names, missing/unreadable paths, broken symlinks, unreadable `SKILL.md` files, duplicate keys), index freshness and read-only diff counts (`added`/`modified`/`removed`, `metadata_drift`), lockfile status, MCP availability and MCP client setups (`clients`); `--check NAME` is repeatable to run targeted checks, `--strict` exits 1 on warnings or errors, and `--format github` emits GitHub Actions annotations for warn/error checks. |
| `skills find/list/search/open/validate/index` | The MCP catalog as JSON, same payloads as the MCP tools. |
| `mcp` | Run the MCP stdio server (also `bin/poneglyph-mcp` and `python -m poneglyph.mcp`). |
| `tools export --format openai/anthropic/mcp/openapi` | MCP tool definitions for other runtimes. |
| `setup [--client ...] [--dry-run] [--status [--json]] [--print-config]` | Register the MCP server with agent hosts, or inspect supported client configs read-only with `--status [--json]` (it also says when a host starts another copy of Poneglyph: `this_copy` is `true`, `false` or `null` for unclear). |
| `uninstall` | Remove an installation made by `tools/install.py`: its program folder and the skill files it wrote. |

Every index command also takes `--source DIR` (repeatable) to include a directory
for that one call without registering it.
