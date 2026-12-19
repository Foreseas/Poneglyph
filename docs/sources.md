# Sources

[Back to the README](../README.md)

## Add your own skills and notes

```sh
poneglyph sources add ~/my-skills --kind skill      # folders with <name>/SKILL.md
poneglyph sources add ~/notes                       # plain Markdown notes
poneglyph update                                    # index now and list what changed
poneglyph search "deploy checklist"
```

Each source is searched together with the bundled library; results are keyed
`<source>/<id>`. [Sources configuration](#sources-configuration) has the format. The MCP tools serve only the
strict skill library (the bundled one plus folders in `PONEGLYPH_SKILL_ROOT`, see [the strict library format](library-format.md)); your own notes appear in the command line and the web UI.

## Sources configuration

Out of the box the index reads the bundled skill library
([`src/poneglyph/sources.default.json`](../src/poneglyph/sources.default.json)). Everything else is
configuration of one machine and is not part of the repository. A source is a directory plus
glob patterns:

```json
{
  "sources": [
    {"name": "team-notes", "path": "~/notes", "kind": "knowledge", "category": "notes",
     "patterns": ["*.md"], "exclude": ["*.bak*", "_*"], "drop_revisions": true}
  ]
}
```

Fields: `name` (`[a-z0-9._-]`), `path` (`~`, `{package}` and `{install}` are expanded),
`kind` (`skill`, `guide` or `knowledge`), `category`, `patterns` and `exclude` (globs on the
relative path or the file name), `description` and `drop_revisions` (skip `name-rN.md` when
`name.md` exists). A missing directory is not an error; `update` and `sources` report it.
Hidden files, symbolic links (also linked folders below the source directory) and files over
2 MB are skipped. `patterns` and `exclude` must be lists of relative globs; a bad value is reported
as an error with code 2.

Four layers make up the source list; later ones add to earlier ones:

1. the default file above (replace the file with `PONEGLYPH_CONFIG`);
2. the user config `sources.json` in the config directory (`PONEGLYPH_CONFIG_DIR`, else
   `$XDG_CONFIG_HOME/poneglyph`, else `~/.config/poneglyph`), in the format shown above;
3. local additions in `var/sources.local.json`, written by `poneglyph sources add`
   (not tracked by git, so `update --pull` keeps them);
4. one-off directories from `--source DIR` or `PONEGLYPH_EXTRA_SOURCES`
   (separated by `:` on Linux, `;` on Windows); these are never written to the index file
(`update --json` reports `"written": false`).

The config directory can also hold a `lexicon/` folder with additional `synonyms*.json`,
`glossary*.json` and `flags*.json` files (see [How search works](search.md#how-search-works)).

```mermaid
flowchart LR
    A["1. Default file<br/>sources.default.json<br/>(or PONEGLYPH_CONFIG)"] --> E[Source list]
    B["2. User config<br/>&lt;config dir&gt;/sources.json"] --> E
    C["3. Local additions<br/>var/sources.local.json<br/>(poneglyph sources add)"] --> E
    D["4. One-off directories<br/>--source / PONEGLYPH_EXTRA_SOURCES<br/>(never written to the index)"] --> E
```

## Adding new knowledge

1. Put a skill folder (`<name>/SKILL.md`) or a Markdown note (`<name>.md`) into a configured
   source directory, or register a directory with `poneglyph sources add DIR`.
2. Run `poneglyph update`. It rebuilds the index and lists what was added, removed or changed.

Reads notice changed files on their own (they compare a cheap signature of file
names, sizes and modification times) and rebuild the index when needed, so
`update` is the explicit "index now and show me what changed" step.

Files may use any reasonable frontmatter: nested `metadata:` with any
indentation, `- item` lists, `[a, b]` lists, quoted values and `>` / `|` blocks. Used
fields: `name` (id), `title`, `description` (else the first paragraph), `tags` or
`keywords`, `category` or `categories`, `version`, `example-task`, at the top level or
under `metadata`. A file without frontmatter is indexed by its file name, first
heading and first paragraph.

Categories of an entry: its source's category plus any declared `category` /
`categories` values. `--category X` also matches entries tagged `X`.

Ids: a skill uses its `name` (else its folder name), a Markdown file its file
name, lowercased with spaces and underscores turned into hyphens. If two sources
contain the same id, the first source in the list owns the bare id and the other
entry is reachable as `<source>/<id>`; search output shows that key. If several
files in one source share an id, each of their keys gets a suffix from its relative
path (`<source>/<id>~<16 hex digits>`), and `<source>/<id>` alone is ambiguous.

## State and files

- Index: `var/index.json` in the install (override with `PONEGLYPH_VAR`). An installed
  package without a checkout uses `$XDG_STATE_HOME/poneglyph` when set, else
  `~/.local/state/poneglyph`. The directory is
  ignored by git and is not a build or cache folder, so it survives a box replacement.
- Local sources: `var/sources.local.json`; user config (sources and lexicon): `~/.config/poneglyph`
  (see [Sources](#sources-configuration)).
- Entry points: `bin/poneglyph` and `bin/poneglyph-mcp` run the checkout with
  `python3 -I` (isolated, so a caller's `PYTHONPATH` cannot shadow modules);
  `PONEGLYPH_PYTHON` selects another interpreter.
