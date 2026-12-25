# Search evaluation sets

One JSON object per line: `{"q": question, "expect": [skill ids], "lang": "de|en|mix"}`. A set of questions that no
bundled skill answers has no `expect`; the search must say "no matching skill" there.

Practice sets may be read, tuned on and extended. Held-out sets are frozen (sha256 in
`tests/test_search_eval_thresholds.py`) and only ever measured as a whole: use `--totals`, do not read their misses.

| Set | Questions | Kind | Written from |
| --- | --- | --- | --- |
| `library-devset` | 120 | practice | 60 English and 60 German everyday questions over the whole library |
| `tasks-de-devset` | 70 | practice | the example tasks of 70 random skills, retold in German |
| `short-devset` | 109 | practice | 109 random skills as an agent would search: 2 to 6 English words |
| `devset-answered` | 22 | practice | questions that counted as "no skill" until a skill for them was added |
| `devset-public` | 124 | practice | the first 80 skills, by the maintainer |
| `devset-keywords` | 58 | practice | one or two words: acronyms, tool names, topics |
| `library-negatives-dev` | 59 | practice, no skill | everyday and technical questions |
| `devset-negatives` | 49 | practice, no skill | mixed |
| `devset-negatives-everyday` | 81 | practice, no skill | household, health, travel, school |
| `devset-negatives-tech` | 49 | practice, no skill | consumer tech and office questions that sound technical |
| `library-holdout` | 120 | held out | like `library-devset`, other skills |
| `tasks-de-holdout` | 80 | held out | like `tasks-de-devset`, other skills |
| `short-holdout` | 100 | held out | like `short-devset`, other skills, 18 of them in German |
| `holdout-public` | 240 | held out | the first 80 skills, written from the catalog alone |
| `library-negatives-holdout` | 60 | held out, no skill | like `library-negatives-dev` |
| `negatives-holdout` | 37 | held out, no skill | written independently of the code |

What to keep in mind when reading the numbers:

- The `library-*`, `tasks-de-*` and `short-*` questions were written by the author of the search changes of December 2026. The
  person who phrases a question like this knows the library, so real questions will do somewhat worse.
- The library grew from 80 to 1,219 skills. Questions of the "no skill" sets that a new skill answers were
  taken out (48 in all) and, where the answer is clear, moved to `devset-answered` (22).
- A skill that covers the same task as the expected one counts as right (`src/poneglyph/data/overlaps.json`).

Run against the bundled library only (no user configuration, throw-away index):

```sh
export PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d)
python3 tools/eval_search.py tests/fixtures/search_eval/library-devset.jsonl           # ranking
python3 tools/eval_search.py tests/fixtures/search_eval/library-devset.jsonl --find    # is the right skill in the list of "find"?
python3 tools/eval_search.py tests/fixtures/search_eval/devset-negatives.jsonl --negatives
python3 tools/eval_search.py tests/fixtures/search_eval/library-holdout.jsonl --totals
```
