# Frozen search evaluation sets

- holdout-public.jsonl: queries written independently of the code from the skill catalog only
  (240 queries whose expected skills are in the bundled library). Do not tune on this set.
- devset-public.jsonl: queries written by the maintainer and used for tuning (125 queries).

- devset-negatives.jsonl: 59 queries that no bundled skill answers ({"q", "lang"}); the search must
  report "No matching skill found". Measured with `PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d) python3 tools/eval_search.py --negatives SET.jsonl`.

- devset-negatives-everyday.jsonl (100) and devset-negatives-tech.jsonl (60): more tuning negatives, everyday
  questions and consumer tech or office questions that sound technical but have no skill.
- devset-keywords.jsonl: 60 short keyword queries (acronyms, tool names, two-word topics) with their skill.

- negatives-holdout.jsonl: 45 queries without a matching skill, written independently of the code and evaluated
  once after the code was frozen (60.0 % rejected on the bundled library). Do not tune on this set.

Format: one JSON object per line, {"q": query, "expect": [skill ids], "lang": "de|en|mix"}.

Run against the bundled library only (no user config, throw-away index):

    PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d) python3 tools/eval_search.py tests/fixtures/search_eval/holdout-public.jsonl
