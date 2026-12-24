# Search quality: what was measured

[Back to the README](../README.md)

Measured on the bundled library (1,172 skills) without any user configuration, with the question sets in
[`tests/fixtures/search_eval/`](../tests/fixtures/search_eval/README.md). "Before" is version 0.2.6 as of
commit `bc2797f`, "now" is the search described in [How search works](search.md#how-search-works). Both were
measured with the same questions and the same rule: a skill that covers the same task as the expected one is right.

## Held-out questions

These sets were not used for tuning. "First" means the right skill is the first hit of `search`.

| Set | Questions | First, before | First, now | No hit at all, before | No hit at all, now |
| --- | --- | --- | --- | --- | --- |
| `library-holdout`: everyday questions, whole library | 120 | 60.0 % | 80.8 % | 32.5 % | 16.7 % |
| `tasks-de-holdout`: whole German sentences | 80 | 42.5 % | 73.8 % | 45.0 % | 20.0 % |
| `short-holdout`: 2 to 6 words, as an agent searches | 100 | 82.0 % | 94.0 % | 11.0 % | 3.0 % |
| `holdout-public`: the first 80 skills | 240 | 92.9 % | 95.8 % | 2.1 % | 3.3 % |

By language, `short-holdout` went from 90 % to 95 % in English and from 44 % to 89 % in German; `library-holdout`
from 77 % to 85 % in English and from 43 % to 77 % in German.

| Set without a matching skill | Questions | "No matching skill", before | Now | Confident wrong hit, before | Now |
| --- | --- | --- | --- | --- | --- |
| `library-negatives-holdout` | 60 | 83.3 % | 91.7 % | 6.7 % | 1.7 % |
| `negatives-holdout` | 37 | 83.8 % | 91.9 % | 5.4 % | 2.7 % |

## What `poneglyph find` does with them

| Set | Opens the right skill | Offers it (up to 3) | Only names it as closest | Does not find it | Opens a wrong skill |
| --- | --- | --- | --- | --- | --- |
| `library-holdout` | 51.7 % | 30.8 % | 11.7 % | 5.0 % | 0.8 % |
| `tasks-de-holdout` | 33.8 % | 43.8 % | 16.2 % | 3.8 % | 2.5 % |
| `short-holdout` | 78.0 % | 17.0 % | 2.0 % | 1.0 % | 2.0 % |
| `holdout-public` | 85.4 % | 11.2 % | 2.1 % | 1.2 % | 0.0 % |

Of the 97 held-out questions without a skill, 89 got a clear "no", 7 got descriptions to choose from and 1 opened a
wrong skill.

## How far these numbers carry

- **They are somewhat too good.** Except for `holdout-public` and `negatives-holdout`, the questions were written by the
  author of the search changes, who knows the library. Real questions will do worse. A set written by
  someone else would be the most useful next step.
- **All sets except `short-holdout` were measured twice**, because the word pairs of `english.py` and the rule against
  near ties came after the first run. The first run gave 82.5 % for `library-holdout` and 73.8 % for
  `tasks-de-holdout`. No single question of a held-out set was looked at.
- **On practice questions one number got worse:** of 81 everyday questions without a skill, 84.0 % now get no hit, before
  90.1 %. The extra hits are marked as weak, and `find` opens none of them.
- **They measure whether the right skill is found, not whether it helps.** For that see the `evaluation` field of a skill.
- **Whether an agent asks at all is not measured here.** That depends on the agent and needs sessions with a model.

`tests/test_search_eval_thresholds.py` holds a floor a few points below each of these numbers; the CI job
"search quality" fails when a change falls below it.

## Other checks

`tools/delivery_test.py` finds and opens every real skill in fresh processes and compares the delivered bytes with the
file on disk (sha256); the MCP golden tests pin the MCP tool results. `tools/calibrate_match.py` fits the match strength
again and prints what each threshold lets through.

## Reproduce

```sh
export PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d)
python3 tools/eval_search.py tests/fixtures/search_eval/library-holdout.jsonl --totals
python3 tools/eval_search.py tests/fixtures/search_eval/library-holdout.jsonl --totals --find
python3 tools/eval_search.py tests/fixtures/search_eval/negatives-holdout.jsonl --totals --negatives
PONEGLYPH_EVAL=1 python3 -m pytest tests/test_search_eval_thresholds.py
```

## Query guide (measured with version 0.2.3, 80 skills)

When a search finds nothing or only weak matches, the answer includes a short query guide. A model answered the guide
for 45 questions without a matching skill and for the 11 questions whose first hit was a weak match: it either gave one
new search query or said that no skill fits.

| Measure | Original query | With guide |
| --- | --- | --- |
| Questions without a skill: correct "no skill" | 42/45 | 36/45 |
| Weak first hit: right skill first | 6/11 | 9/11 |
| Weak first hit: right skill among three | 10/11 | 11/11 |

The guide helps the questions that have a skill, but new searches for the others more often land on a wrong hit.
