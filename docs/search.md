# Search and opening entries

[Back to the README](../README.md)

## Overview

Poneglyph is a shared skill browser for AI agents. A *skill* is a Markdown file
(`SKILL.md`) with step-by-step guidance for one kind of task, for example "store
passwords safely" or "add retries with backoff". Poneglyph lets an agent (or you)
find the right skill for a task and read it, through a command line, a small local
web UI, or the MCP tools `skill_find` and `skill_open` (and `skill_search` and `skill_list` for more details).

It ships with a library of 1,321 skills, from security, APIs and databases to household,
health, travel and work, and it can index your own folders of skills and notes as well. It is
pure Python standard library: no runtime dependencies, no network calls, no model calls at search time.

## Find: a short list to choose from

`poneglyph find "<2 to 6 key words>"` is the command for an agent in the middle of a task. It lists up to eight skills, best
match first, each with its name, its [check label](#how-well-was-a-skill-checked) and one or two sentences. The agent picks the
one that fits the task and reads it with `poneglyph open NAME`.

**The program searches, the agent chooses.** A search sees a few words; the agent knows the whole task. So the order is only a
hint, and a wrong first place does no harm as long as the right skill is in the list
([how often it is](search-v2-proof.md#is-the-right-skill-in-the-list-of-find)).

- When no skill matches well, the list starts with `No skill matches "..." well` and shows the closest ones all the same: one of
  them can be right when the task was put in other words. When no skill contains a word of the query, there is no list.
- If none fits, the agent searches once more with other English words, or goes on without a skill. That is a normal result.
- The sentences are the start of the skill's description and, if there is one, its "Not for ..." (or "Not when ...") part, cut to about 200 and 90 characters.
- `--limit N` sets the length of the list (1 to 20), `--json` prints it with key, full description and path, and the filters of
  `search` (`--category`, `--tag`, `--in`, `--kind`) work here too. The exit code is 0, also when nothing matches.
- MCP hosts get the same list from the tool [`skill_find`](mcp-contract.md#contract).

## How well was a skill checked?

If something was done to check a skill, results and the opened skill say so with a short label. It is read from the skill's own metadata
([review fields](library-format.md#optional-review-fields)):

| Label | Meaning | Skills in the library |
| --- | --- | --- |
| checked against sources | The text was compared with the sources it cites. | 61 |
| partly checked against sources | The same for a part of the text. | 42 |
| tested, helped | Answers with the skill scored better than answers without it in a blind test. | 116 |
| tested, no gain | The same test showed no difference or a worse result. | 128 |

The other 835 skills have no label: their text was neither compared with its sources nor tested. A label says what was done, not that
the content is right, and so far each test used a single question. When a skill was compared with its sources, `open` also names what the
comparison did not cover. Labels never change the order of the results.

## Query tips

`search` prints ranked results with a key such as `library/store-and-verify-passwords`
and, when the first hit is clear, the command to open it. `open` prints the whole skill. Queries work best as 2-6 words that name the task ("retry backoff", "cancel gym contract", "Wasserhahn tropft"); German and English both work, and so do whole sentences.
If nothing fits, Poneglyph says "No matching skill found" instead of guessing, and prints a
short guide with topics and example queries.

Other useful first commands:

```sh
poneglyph categories --topics     # what the library covers, by topic
poneglyph search --category garden-and-plants "compost"
poneglyph list                    # every entry
poneglyph serve                   # web UI on http://127.0.0.1:8765/
poneglyph search "rate limits" --json   # machine-readable output
```

## Opening entries

Search understands German, English and mixed queries, synonyms, typos and word forms
(see [How search works](#how-search-works)). `open` accepts the full key `<source>/<id>` (`library/store-and-verify-passwords`),
which is the form search results and the hint after a search print, a bare id only when it names
exactly one entry, or a file path, and
prints up to three header lines (the entry, how it was checked, its other files) followed by the text. A skill comes without the
metadata at the top of its file: that is on average 30 % of the file and serves the search, not the reader. `--raw` into a pipe
prints the whole file, byte for byte, `--json` everything machine-readable and `--metadata` the main fields. Unknown ids get "did you mean" suggestions.

Many skills have further files such as `references/secret-rotation-tables.md`, which hold tables and details for special cases. The
header names them, the text of the skill says when they are needed, and `open NAME --file references/secret-rotation-tables.md`
prints one of them. Only the files that the header lists can be opened this way.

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
- Stems: a light English and German suffix stemmer (`retries`/`retry`, `zeitzonen`/`zeitzone`). Words that the rules would join
  wrongly keep their own stem (Rechnung is no Rechner), and `english.py` lists nouns and verbs of the same task and British and American spellings
  (`preparation`/`prepare`, `organise`/`organize`).
- Verb forms: a German form is traced back to an infinitive the glossary knows, also when its prefix stands at the end of the clause
  (`stürzt ... ab` to `abstürzen`, `gekaufte` to `kaufen`); see `german.py`.
- Compounds: an unknown long German word is split into two known parts (`kleidungsstil`), and each part receives glossary
  translations. Two words that an entry writes as one meet it (`heat stroke`, `heatstroke`), and an entry that writes `sign-up` is found with `signup`.
- Typos: a word that occurs nowhere in the index is matched against the metadata vocabulary
  with Damerau-Levenshtein (OSA) distance 1, or 2 for words of 10+ letters (`klediung` finds `kleidung`).
- Everyday words: `everyday.py` lists about 1,500 English and German words that carry the question, not its topic ("eigentlich", "anyone", "zwei"). They
  count little, so a long sentence is not marked down because a skill does not contain them.
- Search phrases: `src/poneglyph/data/synonyms*.json` lists, per entry id, how people ask for the task ("smoke alarm chirps",
  "Abfluss verstopft"). A phrase that makes up the whole query counts much more than its words scattered over an entry. An entry without such phrases, such as one of your own
  skills, is known by its id, title and longer tags instead.
- Translations: `glossary*.json` holds English/German word pairs, looked up at search time. A translated hit scores below a hit on the word itself.
  More files of all these names can be placed in `<config dir>/lexicon/`. They are plain data, filtered on load
  (short plain terms only), and the index is rebuilt when they change.
- Ranking: identifier, title, tags, description and example task weigh most, then search phrases,
  translations and the body. A rare word counts more than a common one, and an entry that covers only a part of the query loses
  score. Real skills rank above guides and notes; notes marked as unreviewed
  drafts ("Status: draft") or superseded ("(ersetzt)", "superseded by") rank lower; a
  `flags*.json` file in the lexicon folder can add markers. A query
  equal to an id ranks that entry first.
- Match strength: each hit has a `match` from 0 to 1, how likely it is the skill that was asked for. It is one formula over three signals: the
  score, the share of the query that the entry's own fields name (rare words count more), and the lead over the best other skill. Its numbers are fitted by
  `tools/calibrate_match.py` on the practice questions, not set by hand.
- No-match gate: a best hit below a match strength of 0.2 is a coincidental overlap. The answer is then "No matching skill
  found" (CLI exit code 0, web UI and `/api/search` with a `message`) instead of unrelated hits.
  A query that names an entry by id, a one-word query that is an entry's own name ("ssrf") and a query that spells a run of its id words ("cross site
  scripting") always count. Indexes with fewer than 30 entries are not gated.
- Query guide: when a search finds nothing or only weak matches, the answer also carries a short guide
  (at most about 120 words) so a caller can search again in a targeted way: how to phrase a query
  (2-4 core terms, German or English, technical term plus activity), the topics with entry counts,
  three example queries built from the index, the three closest entries marked "closest", and the
  sentence "If none fits, no skill exists for this task; proceed without one." The CLI prints it as a
  text block, `--json` and `/api/search` add the object `"guidance"` (structured fields plus
  `"text"`), and the MCP `skill_search` adds the same object as its last field. Answers with a
  strong hit do not contain it.
- Weak matches: a returned hit is marked low confidence when it is not named by id, the index has at
  least 30 entries and its match strength is below 0.5. The CLI appends " (weak match)" to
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
report the parsed query terms, which of them count as everyday words, their translations and typo repairs, the fields each term matched, the match
strength with its signals (`evidence`, `lead`) and the gate decision.

Quality checks (read-only): `tools/eval_search.py` measures a question set, with `--find` how often the right skill is in the list of
`poneglyph find` and with `--negatives` a set of questions without a matching skill. What was measured, and how far it carries, is in [Search quality](search-v2-proof.md).
`python3 tools/delivery_test.py` runs `search` and `open --raw` in fresh processes for every real skill and compares the delivered
bytes with the file on disk (sha256).

## Web UI

```sh
poneglyph serve --port 8765
# open http://127.0.0.1:8765/
```

Pages: `/` (search box with `/`, `Esc` and `j`/`k` result navigation shortcuts, matched term
highlighting, categories, sources, kinds, Top Tags sidebar, clickable tag pills, active filter chips,
browse sorting via `?sort=key|title|source|kind`, browse pagination (100 entries per page by default, `?limit=` up to 100 and `?offset=`, previous/next links keep the active filters), results for `?q=`, `?category=`, `?source=`,
`?kind=`, `?tag=`, and an optional `?explain=1` toggle rendering matched terms, translations, field
matches and the gate decision; `?category=` also takes a topic) and `/skill/<key>` (description, metadata summary, clickable tag pills,
copyable `poneglyph open` command bar, a table-of-contents anchor bar for multi-heading entries and full text).
JSON: `/api/health` (with read-only `index_fresh`/`stale` metadata), `/api/list` (with optional `category`, `source`, `kind`, `tag`, `sort`, `limit`, `offset`), `/api/search?q=` (with optional `limit`/`offset` pagination returning `total`, `limit`, `offset`), `/api/explain?q=`, `/api/entry/<key>` (plus `?metadata=1`
for structured metadata, `?toc=1` for Markdown headings, or `?section=<heading>` for one section without the full body), `/api/categories` and `/api/tags` (both with optional `min_entries`/`limit`), `/api/sources`,
`/api/stats` (with read-only `index_fresh`/`stale` metadata; all endpoints support `HEAD` and `ETag`/`If-None-Match` 304). The server only binds loopback addresses
(`127.0.0.1`, `::1`, `localhost`) and refuses anything else. It is read-only, escapes
all content and runs until stopped (Ctrl+C or kill); it is not started
automatically.
