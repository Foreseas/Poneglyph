# Search v2: quality summary

Measured on the bundled skill library (80 skills) with no user config, using the frozen public eval sets in
`tests/fixtures/search_eval/`.

| Set | Queries | Top-1 | Top-3 | Top-10 |
| --- | --- | --- | --- | --- |
| holdout-public.jsonl (written independently of the code, not used for tuning) | 240 | 95.8 % | 99.2 % | 99.6 % |
| devset-public.jsonl (used for tuning) | 125 | 96.0 % | 98.4 % | 98.4 % |

By language (holdout): de 22 queries 86.4 % / 95.5 %, en 137 queries 97.1 % / 99.3 %, mix 81 queries 96.3 % / 100 %
(Top-1 / Top-3).

Other checks: `tools/delivery_test.py` finds and opens every real skill in fresh processes and compares the
delivered bytes with the file on disk (sha256); the MCP golden tests pin the MCP tool results byte for byte.

## No-match gate

A query that no skill answers is reported as "No matching skill found" (see "How search works" in the README).
The negative sets contain queries without a matching skill; the table shows the share that is correctly
rejected on the bundled library (80 skills), no user config.

| Set | Queries | Rejected |
| --- | --- | --- |
| devset-negatives.jsonl (used for tuning) | 59 | 96.6 % (57) |
| negatives-holdout.jsonl (written independently of the code, evaluated once after the code was frozen) | 45 | 60.0 % (27) |

Adding the gate cost the tuning set a little (positives, before / after: Top-1 97.6 % / 96.0 %, Top-3 100 % / 98.4 %);
the positive holdout is unchanged. On the independent negative set the target of 90 % was not reached: the
misses are mostly long queries whose words overlap many skills by accident at a low score, and queries that
name a topic of a skill outside the bundled library (for example printing). The set is frozen; a new
independent set is needed before the gate is tuned further.

## Reproduce

```
PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d) python3 tools/eval_search.py tests/fixtures/search_eval/holdout-public.jsonl
python3 tools/delivery_test.py
PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d) python3 tools/eval_search.py --negatives tests/fixtures/search_eval/negatives-holdout.jsonl
PONEGLYPH_EVAL=1 python3 -m pytest tests/test_search_eval_thresholds.py
```

## Query guide

When a search finds nothing or only weak matches, the answer includes a short query guide (see README).
A model answered the guide for 45 questions without a matching skill and for the 11 positive holdout questions
whose top-1 was a weak match: it either gave one new search query or said that no skill fits.

| Measure | Baseline (original query) | With guide |
| --- | --- | --- |
| Negatives: correct "no skill" | 42/45 | 36/45 |
| Positives with weak top-1: Top-1 | 6/11 | 9/11 |
| Positives with weak top-1: Top-3 | 10/11 | 11/11 |

The guide helps the positive questions, but on the negative questions the new searches more often land on a
strong hit for an entry outside the bundled library, so fewer negatives end as "no skill".
