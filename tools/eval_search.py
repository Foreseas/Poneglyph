#!/usr/bin/env python3
"""Measure skill search quality on a JSONL query set (Top-1 / Top-3, and the decision of "poneglyph find").

Each line: {"q": "...", "expect": ["skill-id", ...], "lang": "de|en|mix"}.
A query counts as a Top-k hit when any expected id is among the first k results
of the configured index (same code path as "poneglyph search"). A skill that covers the same task as an
expected one (src/poneglyph/data/overlaps.json) is right too. Read-only.

With --negatives the set holds queries that no entry answers ({"q": "...", "lang": "..."}; an
"expect" list must be empty or absent). A negative is correct when the search reports no match.

--find measures what "poneglyph find" does with each query instead: opens the right skill, offers it among
up to three, names it as the closest one, or fails.

--totals prints no single query. Use it for the held-out sets: whoever reads their misses starts to tune on them.

    PONEGLYPH_CONFIG_DIR=/nonexistent PONEGLYPH_VAR=$(mktemp -d) python3 tools/eval_search.py SET.jsonl [--negatives] [--find] [--totals] [--json OUT.json] [--md OUT.md] [--label NAME]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import __version__  # noqa: E402
from poneglyph.index import lexicon, load_index  # noqa: E402
from poneglyph.search import QueryError  # noqa: E402


def load_set(path: Path, raw: bytes | None = None, negatives: bool = False) -> tuple[list[dict], list[int]]:
    """Validated cases plus the numbers of skipped paste artifacts.

    A line that does not start with "{" (a code fence, a "Code-Snippet" label) is skipped and
    reported; a line that starts with "{" must be a valid row. An empty set is an error."""
    raw = path.read_bytes() if raw is None else raw
    cases: list[dict] = []
    skipped: list[int] = []
    for number, line in enumerate(raw.decode("utf-8").splitlines(), 1):
        line = line.strip()
        if not line:
            continue
        if not line.startswith("{"):
            skipped.append(number)
            continue
        try:
            item = json.loads(line)
        except ValueError as error:
            raise SystemExit(f"{path}:{number}: invalid JSON: {error}")
        expect = item.get("expect") if isinstance(item, dict) else None
        if negatives:
            if not isinstance(item.get("q"), str) or not item["q"].strip() or expect not in (None, [], ""):
                raise SystemExit(f"{path}:{number}: a negative case needs q (string) and no expected ids")
            cases.append({"line": number, "q": item["q"], "expect": [], "lang": str(item.get("lang", ""))})
            continue
        if isinstance(expect, str):
            expect = [expect]
        if (not isinstance(item.get("q"), str) or not item["q"].strip() or not isinstance(expect, list)
                or not expect or not all(isinstance(e, str) and e for e in expect)):
            raise SystemExit(f"{path}:{number}: need q (string) and expect (non-empty list of ids)")
        cases.append({"line": number, "q": item["q"], "expect": list(expect), "lang": str(item.get("lang", ""))})
    if not cases:
        raise SystemExit(f"{path}: no test cases")
    return cases, skipped


def accepted(expect: Iterable[str]) -> set[str]:
    """The expected ids and the skills that cover the same task."""
    ids = set(expect)
    return ids.union(*(lexicon().overlaps.get(entry.split("/", 1)[-1], frozenset()) for entry in ids))


# What "poneglyph find" can do with a query, best first. Queries without a skill: "clear no" is right.
FIND_WITH_SKILL = ("opened right", "offered", "named as closest", "not found", "opened wrong")
FIND_WITHOUT_SKILL = ("clear no", "offered", "opened wrong")


def evaluate_find(cases: list[dict], index=None) -> dict:
    """How often each outcome of Index.find occurs. The outcomes of a query with a skill and of one without
    differ, so a set must hold only one kind (load_set checks that)."""
    index = index or load_index()
    rows = []
    for case in cases:
        try:
            found = index.find(case["q"])
        except QueryError as error:
            raise SystemExit(f"invalid query at line {case['line']}: {error}") from error
        ids = [skill["id"] for skill in found["skills"]]
        if case["expect"]:
            right = accepted(case["expect"])
            right |= {key.split("/", 1)[-1] for key in right}
            if found["outcome"] == "open":
                outcome = "opened right" if ids[0] in right else "opened wrong"
            elif right & set(ids):
                outcome = "offered"
            else:
                closest = {key.split("/", 1)[-1] for key in found.get("closest", ())}
                outcome = "named as closest" if right & closest else "not found"
        else:
            outcome = {"open": "opened wrong", "choose": "offered", "none": "clear no"}[found["outcome"]]
        rows.append({**case, "outcome": outcome, "got": ids or found.get("closest", [])})
    counts = Counter(row["outcome"] for row in rows)
    order = FIND_WITH_SKILL if cases and cases[0]["expect"] else FIND_WITHOUT_SKILL
    return {"n": len(rows), "share": {name: round(100 * counts[name] / len(rows), 1) for name in order}, "rows": rows}


def evaluate_negatives(cases: list[dict], index=None) -> dict:
    """Share of queries for which the search correctly reports no match."""
    index = index or load_index()
    rows = []
    for case in cases:
        try:
            hits = index.search(case["q"], limit=3)
        except QueryError as error:  # an unusable query must not count as a correct rejection
            raise SystemExit(f"invalid query at line {case['line']}: {error}") from error
        rows.append({**case, "rejected": not hits, "got": [h["id"] for h in hits], "score": hits[0]["score"] if hits else None})
    n = len(rows)
    good = sum(1 for r in rows if r["rejected"])
    by_lang = {}
    for lang in sorted({r["lang"] for r in rows}):
        subset = [r for r in rows if r["lang"] == lang]
        by_lang[lang] = {"n": len(subset), "rejected": sum(1 for r in subset if r["rejected"])}
    return {"n": n, "rejected": good, "share": round(100 * good / n, 1) if n else 0.0, "by_lang": by_lang,
            "misses": [r for r in rows if not r["rejected"]], "rows": rows}


def negatives_markdown(result: dict, label: str, meta: dict) -> str:
    lines = [f"# Negative eval: {label}", "",
             f"- set: {meta['set']} (sha256 {meta['sha256']})",
             f"- poneglyph {meta['version']}, commit {meta.get('commit') or 'n/a'}, run {meta['run']}",
             f"- correctly rejected: {result['rejected']} of {result['n']} = {result['share']} %", "",
             "| lang | N | rejected |", "| --- | --- | --- |"]
    lines += [f"| {k} | {v['n']} | {v['rejected']} |" for k, v in result["by_lang"].items()]
    lines += ["", f"## Misses (a hit was returned): {len(result['misses'])}", "",
              "| line | query | top hits | top score |", "| --- | --- | --- | --- |"]
    for r in result["misses"]:
        lines.append(f"| {r['line']} | {r['q'].replace('|', '/')} | {', '.join(r['got'])} | {r['score']} |")
    return "\n".join(lines) + "\n"


def evaluate(cases: list[dict], index=None) -> dict:
    index = index or load_index()
    known = set(index.by_id) | set(index.by_key)
    rows = []
    for case in cases:
        try:
            hits = index.search(case["q"], limit=10)
        except QueryError as error:
            raise SystemExit(f"invalid query at line {case['line']}: {error}") from error
        got = [h["id"] for h in hits]
        expect = case["expect"]
        right = accepted(expect)
        rank = next((i + 1 for i, hit in enumerate(hits) if hit["id"] in right or hit["key"] in right), None)
        rows.append({**case, "got": got[:5], "rank": rank,
                     "unknown_expect": [e for e in expect if e not in known]})
    n = len(rows)

    def share(k: int, subset=None) -> float:
        subset = rows if subset is None else subset
        return round(100 * sum(1 for r in subset if r["rank"] and r["rank"] <= k) / len(subset), 1) if subset else 0.0

    by_lang = {}
    for lang in sorted({r["lang"] for r in rows}):
        subset = [r for r in rows if r["lang"] == lang]
        by_lang[lang] = {"n": len(subset), "top1": share(1, subset), "top3": share(3, subset)}
    return {
        "n": n, "top1": share(1), "top3": share(3), "top10": share(10),
        "by_lang": by_lang,
        "unknown_expect": sorted({e for r in rows for e in r["unknown_expect"]}),
        "misses_top1": [r for r in rows if r["rank"] != 1],
        "rows": rows,
    }


def markdown(result: dict, label: str, meta: dict) -> str:
    lines = [f"# Search eval: {label}", "",
             f"- set: {meta['set']} (sha256 {meta['sha256']})",
             f"- poneglyph {meta['version']}, commit {meta.get('commit') or 'n/a'}, run {meta['run']}",
             f"- skipped non-JSON lines (paste artifacts): {meta['skipped_non_json_lines'] or 'none'}",
             f"- N = {result['n']}, Top-1 = {result['top1']} %, Top-3 = {result['top3']} %, Top-10 = {result['top10']} %", ""]
    lines += ["| lang | N | Top-1 | Top-3 |", "| --- | --- | --- | --- |"]
    lines += [f"| {k} | {v['n']} | {v['top1']} | {v['top3']} |" for k, v in result["by_lang"].items()]
    if result["unknown_expect"]:
        lines += ["", "Expected ids not in the index: " + ", ".join(result["unknown_expect"])]
    lines += ["", f"## Misses (not at rank 1): {len(result['misses_top1'])}", "",
              "| line | query | expected | rank | got (top 3) |", "| --- | --- | --- | --- | --- |"]
    for r in result["misses_top1"]:
        lines.append(f"| {r['line']} | {r['q'].replace('|', '/')} | {', '.join(r['expect'])} | "
                     f"{r['rank'] or '-'} | {', '.join(r['got'][:3])} |")
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("set", type=Path)
    parser.add_argument("--negatives", action="store_true", help="the set holds queries that must return no match")
    parser.add_argument("--find", action="store_true", help='measure the decision of "poneglyph find"')
    parser.add_argument("--totals", action="store_true", help="print no single query (for held-out sets)")
    parser.add_argument("--json", type=Path)
    parser.add_argument("--md", type=Path)
    parser.add_argument("--label", default=None)
    parser.add_argument("--commit", default=None)
    args = parser.parse_args(argv)
    raw = args.set.read_bytes()  # one snapshot: the hash is of the bytes that were evaluated
    cases, skipped = load_set(args.set, raw, args.negatives)
    if args.find:
        if args.md:
            parser.error("--find has no Markdown report; use --json")
        result = evaluate_find(cases)
    else:
        result = evaluate_negatives(cases) if args.negatives else evaluate(cases)
    meta = {"skipped_non_json_lines": skipped, "set": str(args.set), "sha256": hashlib.sha256(raw).hexdigest(), "version": __version__,
            "commit": args.commit, "run": datetime.now().astimezone().isoformat(timespec="seconds")}
    label = args.label or args.set.name
    if args.json:
        args.json.write_text(json.dumps({"meta": meta, **result}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if args.md:
        args.md.write_text((negatives_markdown if args.negatives else markdown)(result, label, meta), encoding="utf-8")
    if skipped:
        print(f"  skipped non-JSON lines: {skipped}")
    if args.find:
        print(f"{label}: N={result['n']} " + ", ".join(f"{name} {share}%" for name, share in result["share"].items()))
        good = ("clear no",) if args.negatives else ("opened right", "offered")
        for r in () if args.totals else result["rows"]:
            if r["outcome"] not in good:
                print(f"  {r['outcome']}, line {r['line']}: {r['q']!r} -> {', '.join(r['got'])}")
        return 0
    if args.negatives:
        print(f"{label}: N={result['n']} correctly rejected={result['rejected']} ({result['share']}%)")
        for lang, v in result["by_lang"].items():
            print(f"  {lang}: N={v['n']} rejected={v['rejected']}")
        for r in () if args.totals else result["misses"]:
            print(f"  MISS line {r['line']}: {r['q']!r} -> {', '.join(r['got'])} (score {r['score']})")
        return 0
    print(f"{label}: N={result['n']} top1={result['top1']}% top3={result['top3']}% top10={result['top10']}%")
    for lang, v in result["by_lang"].items():
        print(f"  {lang}: N={v['n']} top1={v['top1']}% top3={v['top3']}%")
    if result["unknown_expect"]:
        print("  unknown expected ids:", ", ".join(result["unknown_expect"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
