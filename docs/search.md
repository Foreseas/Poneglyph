# Search and opening entries

[Back to the README](../README.md)

## Overview

Poneglyph is a shared skill browser for AI agents. A *skill* is a Markdown file
(`SKILL.md`) with step-by-step guidance for one kind of task, for example "store
passwords safely" or "add retries with backoff". Poneglyph lets an agent (or you)
find the right skill for a task and read it, through a command line, a small local
web UI, or the MCP tools `skill_list`, `skill_search` and `skill_open`.

It ships with a library of 80 general software engineering skills (security,
APIs, distributed systems, data, testing, front end), and it can index your own
folders of skills and notes as well. It is pure Python standard library: no
runtime dependencies, no network calls, no model calls at search time.

## Query tips

`search` prints ranked results with a key such as `library/store-and-verify-passwords`
and the command to open the best one. `open` prints the whole skill. Queries work best as 2-4 core terms ("retry backoff", "sql injection", "flaky tests"); German and English both work.
If nothing fits, Poneglyph says "No matching skill found" instead of guessing, and prints a
short guide with categories and example queries.

Other useful first commands:

\`\`\`sh
poneglyph categories              # what is in the index
poneglyph list                    # every entry
poneglyph serve                   # web UI on http://127.0.0.1:8765/
poneglyph search "rate limits" --json   # machine-readable output
\`\`\`

## Opening entries

Search understands German, English and mixed queries, synonyms, typos and word forms
(see [How search works](#how-search-works)). `open` accepts the full key `<source>/<id>` (`library/store-and-verify-passwords`),
which is the form search results and the hint after a search print, a bare id only when it names
exactly one entry, or a file path, and
prints one header line followed by the file; `--raw` into a pipe prints only the file, byte for byte, and
`--json` everything machine-readable. Unknown ids get "did you mean" suggestions.

A bare id that names entries in several sources is ambiguous: `open` (also with `--raw` or `--json`)
prints nothing on stdout, lists every candidate on stderr as `<source>/<id>` with its path, and exits
with code 2, the same code as for an unknown id. With `--json` the error is a JSON object on stdout
with `"ambiguous": true` and a `candidates` list (`key`, `source`, `path`). The web UI and
`/api/entry/<id>` answer the same case with HTTP 409 and, for the API, the same JSON object.
Open one candidate by its full key.

A key or a name containing `/` is never turned into a different id: `open foo/bar` does not open
`foo-bar`. If the file of an entry cannot be read any more, `open` fails with code 2 instead of
printing the indexed copy; run `poneglyph update`. With `--json`, every error of the index commands
(`search`, `list`, `open`, `categories`, `update`, `sources`) is a JSON object `{"error": ...}` on stdout.

## How search works

The index search (`search`, the web UI and `/api/search`) is deterministic and runs on the
standard library only; no model or network call happens per search.

- Folding: case, German umlauts (`ä` to `ae`, `ö` to `oe`, `ü` to `ue`, `ß` to `ss`) and accents,
  so `Passwörter` and `passwoerter` match.
- Stems: a light English and German suffix stemmer (`retries`/`retry`, `zeitzonen`/`zeitzone`).
- Typos: a word that occurs nowhere in the index is matched against the metadata vocabulary
  with Damerau-Levenshtein (OSA) distance 1, or 2 for words of 8+ letters (`klediung` finds `kleidung`).
- German compounds: an unknown long word is split into two known parts (`kleidungsstil`), and each part receives glossary translations.
- Synonyms and translations: `src/poneglyph/data/synonyms*.json` lists search terms per entry
  id and `glossary*.json` English/German word pairs (more files of the same names can be placed in
  `<config dir>/lexicon/`). `update` stores each entry's synonym words
  and the glossary translations of its metadata words in the index; a hit there scores below a
  hit on the entry's own words, and the index is rebuilt when these files change. Both are plain
  data, filtered on load (short plain terms only). The `-extra` files were generated and
  filtered (see their `_comment`).
- Ranking: identifier, title, tags, description and example task weigh most, then synonyms,
  translations and the body. Real skills rank above guides and notes; notes marked as unreviewed
  drafts ("Status: draft") or superseded ("(ersetzt)", "superseded by") rank lower; a
  `flags*.json` file in the lexicon folder can add markers. A query
  equal to an id ranks that entry first.
- No-match gate: a query that only overlaps an entry by accident is answered with "No matching skill
  found" (CLI exit code 0, web UI and `/api/search` with a `message`) instead of unrelated hits.
  The best hit counts as an answer when the query names it by id, or when it matches a topic word of
  the query in its own fields (id, title, tags, description, example task, synonyms) with a score
  that grows with the number of matching words. Common words ("write", "test", "api", a glossary
  translation such as "schreiben" to "write") are no topic words, and a match through generated
  expansion words alone does not count. Indexes with fewer than 30 entries are not gated.
- Query guide: when a search finds nothing or only weak matches, the answer also carries a short guide
  (at most about 120 words) so a caller can search again in a targeted way: how to phrase a query
  (2-4 core terms, German or English, technical term plus activity), the categories with entry counts,
  three example queries built from the index, the three closest entries marked "closest", and the
  sentence "If none fits, no skill exists for this task; proceed without one." The CLI prints it as a
  text block, `--json` and `/api/search` add the object `"guidance"` (structured fields plus
  `"text"`), and the MCP `skill_search` adds the same object as its last field. Answers with a
  strong hit do not contain it.
- Weak matches: a returned hit is marked low confidence when it is not named by id, the index has at
  least 30 entries and its score (scaled like the gate) is below 500. The CLI appends " (weak match)" to
  that result line, the web UI shows "weak match", and `--json`, `/api/search` and the MCP tool
  `skill_search` add the field `"low_confidence": true/false` to each hit. Nothing is removed or
  reordered. The MCP `skill_search` uses its own rule: a hit is low confidence when the query has at
  least 3 searchable terms and the hit matched at most one of them, or when it matched at most a quarter
  of them. A strong hit counts as an answer when the query is its id, matches a hyphenated term of it, or
  matches every query term with at least one of them in its id, tags or description; otherwise the MCP
  asks the CLI's no-match gate and returns an empty list when the gate finds no answer, unless the query
  or context names a variant family of one of the leading hits. `skill_list` is unchanged.
  The MCP result also carries `match_quality` per hit and `confident` (see the [MCP contract](mcp-contract.md#contract)).

The MCP tools keep their own 0.2 ranker (`poneglyph.search`) for ordering; the gate above only decides
whether `skill_search` returns its hits or an empty list.

Diagnostics: `poneglyph search QUERY --explain` (with or without `--json`) and `/api/explain?q=`
report the parsed query terms, glossary/fuzzy/compound alternatives, per-term matched fields,
field-evidence tie-break metadata (`field_evidence`, `distinct_field_count`, `matched_fields`) and
the exact confidence gate decision.

Quality checks (read-only): `PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d) python3 tools/eval_search.py SET.jsonl` measures Top-1/Top-3 on a
JSONL query set (`{"q", "expect": [ids], "lang"}`); `python3 tools/delivery_test.py` runs
`search` and `open --raw` in fresh processes for every real skill and compares the delivered
bytes with the file on disk (sha256). `PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d) python3 tools/eval_search.py --negatives SET.jsonl` measures the share of
queries ({"q", "lang"}) that are correctly answered with no match.

## Web UI

```sh
poneglyph serve --port 8765
# open http://127.0.0.1:8765/
```

Pages: `/` (search box with `/`, `Esc` and `j`/`k` result navigation shortcuts, matched term
highlighting, categories, sources, kinds, Top Tags sidebar, clickable tag pills, active filter chips,
browse sorting via `?sort=key|title|source|kind`, browse pagination (100 entries per page by default, `?limit=` up to 100 and `?offset=`, previous/next links keep the active filters), results for `?q=`, `?category=`, `?source=`,
`?kind=`, `?tag=`, and an optional `?explain=1` toggle rendering matched terms, expansions, field
matches and confidence gate decisions) and `/skill/<key>` (metadata summary, clickable tag pills,
copyable `poneglyph open` command bar, a table-of-contents anchor bar for multi-heading entries and full text).
JSON: `/api/health` (with read-only `index_fresh`/`stale` metadata), `/api/list` (with optional `category`, `source`, `kind`, `tag`, `sort`, `limit`, `offset`), `/api/search?q=` (with optional `limit`/`offset` pagination returning `total`, `limit`, `offset`), `/api/explain?q=`, `/api/entry/<key>` (plus `?metadata=1`
for structured metadata, `?toc=1` for Markdown headings, or `?section=<heading>` for one section without the full body), `/api/categories` and `/api/tags` (both with optional `min_entries`/`limit`), `/api/sources`,
`/api/stats` (with read-only `index_fresh`/`stale` metadata; all endpoints support `HEAD` and `ETag`/`If-None-Match` 304). The server only binds loopback addresses
(`127.0.0.1`, `::1`, `localhost`) and refuses anything else. It is read-only, escapes
all content and runs until stopped (Ctrl+C or kill); it is not started
automatically.
