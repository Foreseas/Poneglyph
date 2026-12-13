#!/usr/bin/env python3
"""Delivery test: every real skill can be found and read through the command line.

For each real skill in the index (kind "skill", a SKILL.md from the workflows or
library source) a fresh process runs "<bin> search <query from the name> --json",
opens it by its qualified key with "<bin> open <key> --raw" in a second fresh process.
A skill counts as delivered when the top hit has its id and the bytes printed by
open have the same sha256 as the SKILL.md on disk. Read-only.

    python3 tools/delivery_test.py [--bin LAUNCHER] [--json OUT]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REAL_SOURCES = ("workflows", "library")


def default_command() -> list[str]:
    """Run the checkout through the interpreter: works everywhere, including Windows, where a
    shell script cannot be started directly."""
    return [sys.executable, "-m", "poneglyph"]


def run(command: list[str]) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(ROOT / "src"), env.get("PYTHONPATH", "")]))
    return subprocess.run(command, capture_output=True, timeout=60, env=env)


def check(binary: list[str], entry: dict) -> dict:
    """Search by the skill's name words, then open it by its qualified key and compare the bytes."""
    query = entry["id"].replace("-", " ")
    row = {"skill": entry["key"], "query": query, "top": None, "found": False, "delivered": False, "error": None}
    try:
        found = run([*binary, "search", query, "--json", "--limit", "3"])
        if found.returncode == 0:
            results = json.loads(found.stdout)["results"]
            if results:
                row["top"] = results[0]["key"]
                # a skill whose bare id is shared with another source cannot be the top hit twice
                row["found"] = results[0]["id"] == entry["id"]
        if row["found"] and row["top"] != entry["key"]:
            # the same bare id from another source won: this exact key must still be findable
            qualified = run([*binary, "search", entry["key"], "--json", "--limit", "1"])
            hits = json.loads(qualified.stdout)["results"] if qualified.returncode == 0 else []
            row["found"] = bool(hits) and hits[0]["key"] == entry["key"]
        opened = run([*binary, "open", entry["key"], "--raw"])
        expected = hashlib.sha256(Path(entry["path"]).read_bytes()).hexdigest()
        got = hashlib.sha256(opened.stdout).hexdigest() if opened.returncode == 0 else None
        row.update(sha256_disk=expected, sha256_open=got, bytes=len(opened.stdout),
                   delivered=row["found"] and got == expected)
    except (subprocess.TimeoutExpired, OSError, ValueError, KeyError) as error:
        row["error"] = f"{type(error).__name__}: {error}"
    return row


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--bin", help="launcher to test instead of the default python -m poneglyph")
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    command = [args.bin] if args.bin else default_command()
    listed = run([*command, "list", "--kind", "skill", "--json"])
    if listed.returncode != 0:
        print(listed.stderr.decode(errors="replace"), file=sys.stderr)
        return 2
    skills = [e for e in json.loads(listed.stdout)["entries"]
              if e["source"] in REAL_SOURCES and e["path"].endswith("SKILL.md")]
    rows = [check(command, entry) for entry in skills]
    delivered = sum(r["delivered"] for r in rows)
    share = round(100 * delivered / len(rows), 1) if rows else 0.0
    summary = {"skills": len(rows), "delivered": delivered, "percent": share,
               "failures": [r for r in rows if not r["delivered"]], "rows": rows}
    if args.json:
        args.json.write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    print(f"delivery: {delivered}/{len(rows)} real skills = {share} %")
    for row in summary["failures"]:
        print(f"  FAIL {row['skill']}: query {row['query']!r} top {row['top']} error {row['error']} open sha {row.get('sha256_open')}")
    return 0 if rows and delivered == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
