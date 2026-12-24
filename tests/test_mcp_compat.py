"""MCP compatibility with Poneglyph 0.2.3, pinned by a golden file.

tests/fixtures/mcp_compat/golden.json holds the complete JSON-RPC responses
that the 0.2.3 engine gave for every call in tests/mcp_compat_cases.py
(captured with tools/capture_mcp_golden.py before the rewrite). The rewrite
must return byte-identical tool results: same tool list and schemas, same
payloads (ids, order, scores, fingerprints, contents) and same error texts.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from capture_mcp_golden import capture  # noqa: E402

GOLDEN = json.loads((ROOT / "tests" / "fixtures" / "mcp_compat" / "golden.json").read_text(encoding="utf-8"))


ADDED_HIT_FIELDS = ("match_quality", "variant")
ADDED_RESULT_FIELDS = ("confident", "match_hint", "answer", "variants")


def without_additive_fields(call: dict) -> dict:
    """The recorded call with the fields added after 0.2.3 removed (they are tested in test_match_quality)."""
    call = json.loads(json.dumps(call))
    result = call["response"].get("result")
    if call["name"] != "skill_search" or not result or result.get("isError"):
        return call
    item = result["content"][0]
    result = json.loads(item["text"])
    for key in ADDED_RESULT_FIELDS:
        result.pop(key, None)
    for hit in result["skills"]:
        for key in ADDED_HIT_FIELDS:
            hit.pop(key, None)
    item["text"] = json.dumps(result, indent=2, ensure_ascii=False)
    return call


class McpCompatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = capture()

    def test_tools_list_is_identical(self):
        self.assertEqual(self.current["tools_list"], GOLDEN["tools_list"])

    def test_every_call_matches_the_old_engine(self):
        self.assertEqual(len(self.current["calls"]), len(GOLDEN["calls"]))
        for now, then in zip(self.current["calls"], GOLDEN["calls"]):
            with self.subTest(tool=then["name"], arguments=then["arguments"]):
                self.assertEqual(now["name"], then["name"])
                self.assertEqual(now["arguments"], then["arguments"])
                self.assertEqual(without_additive_fields(now)["response"], then["response"])


if __name__ == "__main__":
    unittest.main()
