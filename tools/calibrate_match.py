#!/usr/bin/env python3
"""Fit the match strength of the skill search (MATCH_* in src/poneglyph/index_search.py).

The search returns, for its best hit, how likely it is the skill that was asked for. That value is a
logistic formula over three signals of the ranking: score, evidence and lead (IndexRanker.match_strength).
This script fits its four numbers and prints what the thresholds then let through.

Training data, never the held-out sets:
* the development questions in tests/fixtures/search_eval (with and without a skill; the one-word keywords
  are left out, because the gate treats a query that is an entry's own name separately),
* the example task of every skill as a question, with all example tasks removed from the index,
* both again with the right skill and everything similar to it taken out: no right answer exists.

    PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d) python3 tools/calibrate_match.py

Standard library only, no model call, about three minutes.
"""

from __future__ import annotations

import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from poneglyph import index_search as engine  # noqa: E402
from poneglyph.index import build_index, lexicon  # noqa: E402
from poneglyph.sources import load_sources  # noqa: E402

SETS = ROOT / "tests" / "fixtures" / "search_eval"
WITH_SKILL = ("library-devset", "devset-answered", "devset-public", "tasks-de-devset", "short-devset")
WITHOUT_SKILL = ("library-negatives-dev", "devset-negatives", "devset-negatives-everyday", "devset-negatives-tech")
QUESTION_WEIGHT, EXAMPLE_WEIGHT = 2.0, 0.5  # written questions count more than constructed ones
SIMILAR = 0.3  # text similarity from which a skill may legitimately answer another one's task
THRESHOLDS = (0.1, 0.2, 0.35, 0.5, 0.65, 0.8, 0.9)


def library_entries() -> list[dict]:
    sources = [source for source in load_sources() if source.name == "library"]
    return build_index(sources, write=False)["entries"]


def cases(name: str) -> list[dict]:
    lines = (SETS / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.startswith("{")]


def signals(ranker: engine.IndexRanker, hit: dict) -> list[float]:
    score = max(1.0, hit["score"] / ranker._score_scale())
    lead = max(-engine.MAX_LEAD, min(engine.MAX_LEAD, math.log(max(hit["lead"], 1e-9))))
    return [1.0, math.log(score), hit["evidence"], lead]


def similar_skills(entries: list[dict]) -> dict[str, set[str]]:
    """Skills whose texts overlap strongly (cosine of tf-idf vectors)."""
    texts = {}
    for entry in entries:
        text = " ".join([entry["title"], entry["description"], *entry["tags"], entry["body"]])
        texts[entry["id"]] = Counter(engine.stem(w) for w in engine.words(text) if w not in engine.STOPWORDS)
    spread = Counter(word for counts in texts.values() for word in counts)
    vectors, postings = {}, defaultdict(list)
    for key, counts in texts.items():
        vector = {w: (1 + math.log(n)) * math.log(len(texts) / spread[w]) for w, n in counts.items() if spread[w] < 0.3 * len(texts)}
        norm = math.sqrt(sum(x * x for x in vector.values())) or 1.0
        vectors[key] = {w: x / norm for w, x in vector.items()}
        for word, x in vectors[key].items():
            postings[word].append((key, x))
    found = {}
    for key, vector in vectors.items():
        shared: dict[str, float] = defaultdict(float)
        for word, x in vector.items():
            for other, y in postings[word]:
                shared[other] += x * y
        found[key] = {other for other, value in shared.items() if value >= SIMILAR and other != key}
    return found


def fit(rows: list[tuple[list[float], int, float]], ridge: float = 0.5) -> list[float]:
    """Weighted logistic regression by Newton's method."""
    size = len(rows[0][0])
    weights = [0.0] * size
    for _ in range(60):
        gradient = [ridge * w if i else 0.0 for i, w in enumerate(weights)]
        hessian = [[ridge if i == j else 0.0 for j in range(size)] for i in range(size)]
        for x, label, importance in rows:
            p = probability(weights, x)
            for i in range(size):
                gradient[i] += importance * (p - label) * x[i]
                for j in range(size):
                    hessian[i][j] += importance * p * (1 - p) * x[i] * x[j]
        step = solve(hessian, gradient)
        weights = [w - s for w, s in zip(weights, step)]
        if max(map(abs, step)) < 1e-9:
            break
    return weights


def solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    rows = [row[:] + [value] for row, value in zip(matrix, vector)]
    for i in range(len(rows)):
        pivot = max(range(i, len(rows)), key=lambda r: abs(rows[r][i]))
        rows[i], rows[pivot] = rows[pivot], rows[i]
        for r in range(len(rows)):
            if r != i:
                factor = rows[r][i] / rows[i][i]
                rows[r] = [a - factor * b for a, b in zip(rows[r], rows[i])]
    return [row[-1] / row[i] for i, row in enumerate(rows)]


def probability(weights: list[float], x: list[float]) -> float:
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, sum(w * v for w, v in zip(weights, x))))))


def table(title: str, rows: list[tuple[list[float], int, float]], weights: list[float]) -> None:
    right = [probability(weights, x) for x, label, _ in rows if label]
    wrong = [probability(weights, x) for x, label, _ in rows if not label]
    print(f"\n{title}: {len(right)} right first hits, {len(wrong)} wrong ones")
    print("match strength at least | right kept | wrong kept")
    for limit in THRESHOLDS:
        kept, slipped = sum(p >= limit for p in right), sum(p >= limit for p in wrong)
        print(f"{limit:>23} | {kept} ({100 * kept / len(right):.1f} %) | {slipped} ({100 * slipped / len(wrong):.1f} %)")


def main() -> int:
    entries = library_entries()
    words = lexicon()
    similar = similar_skills(entries)

    def group(skills) -> set[str]:
        """These skills and the ones that cover the same task."""
        return set(skills).union(*(words.overlaps.get(skill, frozenset()) for skill in skills))

    def row(ranker: engine.IndexRanker, question: str, right: set[str], weight: float, taken_out: set[str]) -> list:
        keys = [key for key, doc in ranker.docs.items() if doc.id not in taken_out]
        hits = ranker.rank(question[:engine.MAX_QUERY_CHARS], keys)
        return [(signals(ranker, hits[0]), int(ranker.docs[hits[0]["key"]].id in right - taken_out), weight)] if hits else []

    ranker = engine.IndexRanker(entries, words)
    questions, examples = [], []
    for name in WITH_SKILL + WITHOUT_SKILL:
        for case in cases(name):
            right = group(case.get("expect") or [])
            questions += row(ranker, case["q"], right, QUESTION_WEIGHT, set())
            if right:
                examples += row(ranker, case["q"], right, EXAMPLE_WEIGHT, right.union(*(similar[skill] for skill in case["expect"])))
    blind = engine.IndexRanker([{**entry, "example_task": None} for entry in entries], words)
    for entry in sorted(entries, key=lambda entry: entry["id"]):
        if entry.get("example_task"):
            right = group([entry["id"]])
            for taken_out in (set(), right | similar[entry["id"]]):
                examples += row(blind, entry["example_task"], right, EXAMPLE_WEIGHT, taken_out)
    weights = fit(questions + examples)
    for name, value in zip(("MATCH_BIAS", "MATCH_SCORE", "MATCH_EVIDENCE", "MATCH_LEAD"), weights):
        print(f"{name} = {value:.2f}  (now {getattr(engine, name)})")
    table("Development questions", questions, weights)
    table("Example tasks of all skills, and questions without their skill", examples, weights)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
