"""Pin the public MCP contract that host integrations rely on.

These tests fail when tool names, input schemas, payload keys, ordering, error
behaviour, handshake fields or the anchor skills change. Such a change is a
breaking interface change: update README "MCP contract" and notify the
consumers first.

Payload and resource checks run against a self-contained fixture skill in a
temporary ``PONEGLYPH_SKILL_ROOT`` so they do not depend on the bundled
catalog's content. Only the anchor-skill test inspects bundled skills.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import __version__
from poneglyph.mcp.__main__ import SERVER_NAME, build_server
from poneglyph.mcp.core.server import PROTOCOL_VERSION
from poneglyph.skills import BUNDLED_SKILLS, load_skill_catalog
from poneglyph.trust import LEVELS

INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
PARSE_ERROR = -32700

ANCHOR_SKILLS = ("design-websites", "build-responsive-layouts", "polish-web-interfaces")
SUMMARY_KEYS = {"id", "name", "description", "version", "tags", "requires", "example_task", "fingerprint"}
SEARCH_HIT_KEYS = SUMMARY_KEYS | {"score", "matched_terms", "low_confidence", "match_quality"}
BROWSE_KEYS = {"skills", "total", "offset", "next_offset", "catalog_fingerprint", "open_tool", "hint"}
OPEN_SKILL_KEYS = SUMMARY_KEYS | {"content", "encoding", "metadata", "compatibility", "resources", "usage"}
OPEN_RESOURCE_KEYS = SUMMARY_KEYS | {"resource", "content", "encoding"}

_BROWSE_PROPERTIES = {
    "tags": {
        "type": "array",
        "items": {"type": "string", "minLength": 1, "maxLength": 100},
        "maxItems": 20,
    },
    "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
    "offset": {"type": "integer", "minimum": 0, "maximum": 5000, "default": 0},
}
REFERENCE_INPUT_SCHEMAS = {
    "skill_find": {  # added after 0.2.6
        "type": "object",
        "properties": {
            "query": {"type": "string", "minLength": 1, "maxLength": 1000},
            "limit": {"type": "integer", "minimum": 1, "maximum": 20, "default": 8},
        },
        "required": ["query"],
        "additionalProperties": False,
    },
    "skill_list": {
        "type": "object",
        "properties": _BROWSE_PROPERTIES,
        "additionalProperties": False,
    },
    "skill_search": {
        "type": "object",
        "properties": {
            **_BROWSE_PROPERTIES,
            "query": {"type": "string", "minLength": 1, "maxLength": 1000},
            "context": {  # optional, added after 0.2.3 (docs/facets.md)
                "type": "string", "maxLength": 4000,
                "description": "Optional project context, such as framework names or the target channel or style; "
                               "it helps pick the skill for the right variant of a task.",
            },
        },
        "required": ["query"],
        "additionalProperties": False,
    },
    "skill_open": {
        "type": "object",
        "properties": {
            "id": {"type": "string", "minLength": 1, "maxLength": 64},
            "fingerprint": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
            "resource": {"type": "string", "minLength": 1},
        },
        "required": ["id"],
        "additionalProperties": False,
    },
}

FIXTURE_ID = "contract-fixture-skill"
FIXTURE_TERM = "quuxcontractprobe"
FIXTURE_TAG = "contract-fixture"
FIXTURE_TEXT_PATH = "references/notes.md"
FIXTURE_TEXT = "Contract notes: Größe, naïve café – ✓\n"
FIXTURE_BINARY_PATH = "assets/blob.bin"
# 0x89 cannot start a UTF-8 sequence, so this must be served as base64.
FIXTURE_BINARY = bytes([0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A, 0xFF, 0xFE, 0x00, 0x80])
FIXTURE_SKILL_MD = (
    "---\n"
    f"name: {FIXTURE_ID}\n"
    f'description: "Fixture skill for the MCP contract tests ({FIXTURE_TERM})."\n'
    "metadata:\n"
    '  version: "1.0.0"\n'
    f'  tags: "{FIXTURE_TAG}, testing"\n'
    '  requires: "code-reading"\n'
    f'  resources: "{FIXTURE_TEXT_PATH}, {FIXTURE_BINARY_PATH}"\n'
    "---\n\n"
    "# Contract fixture\n\n"
    "Only used by tests/test_mcp_contract.py.\n"
)


def write_fixture(root: Path) -> None:
    """Write files as bytes so Windows newline translation cannot alter them."""
    directory = root / FIXTURE_ID
    (directory / "references").mkdir(parents=True)
    (directory / "assets").mkdir()
    (directory / "SKILL.md").write_bytes(FIXTURE_SKILL_MD.encode("utf-8"))
    (directory / FIXTURE_TEXT_PATH).write_bytes(FIXTURE_TEXT.encode("utf-8"))
    (directory / FIXTURE_BINARY_PATH).write_bytes(FIXTURE_BINARY)


class McpContractTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)
        self.root = self.tmp / "skills"
        write_fixture(self.root)
        self.use_skill_roots(self.root)
        self._id = 0

    def use_skill_roots(self, *roots):
        env = patch.dict(os.environ, {"PONEGLYPH_SKILL_ROOT": os.pathsep.join(map(str, roots))})
        env.start()
        self.addCleanup(env.stop)
        self.server = build_server()

    # -- helpers ---------------------------------------------------------
    def rpc(self, method, params):
        self._id += 1
        return self.server.handle({"jsonrpc": "2.0", "id": self._id, "method": method, "params": params})

    def rpc_error(self, method, params):
        response = self.rpc(method, params)
        self.assertNotIn("result", response)
        self.assertEqual(response["id"], self._id)
        return response["error"]

    def call(self, name, arguments):
        result = self.rpc("tools/call", {"name": name, "arguments": arguments})["result"]
        self.assertEqual(set(result), {"content", "isError"})
        self.assertEqual(len(result["content"]), 1)
        self.assertEqual(set(result["content"][0]), {"type", "text"})
        self.assertEqual(result["content"][0]["type"], "text")
        return result

    def payload(self, name, arguments):
        result = self.call(name, arguments)
        self.assertIs(result["isError"], False, result["content"][0]["text"])
        return json.loads(result["content"][0]["text"])

    def tool_error(self, name, arguments):
        result = self.call(name, arguments)
        self.assertIs(result["isError"], True)
        text = result["content"][0]["text"]
        self.assertTrue(text.strip())
        with self.assertRaises(ValueError, msg="tool errors are plain text, not JSON"):
            json.loads(text)
        return text

    def fixture_fingerprint(self):
        return self.payload("skill_open", {"id": FIXTURE_ID})["fingerprint"]

    # -- handshake -------------------------------------------------------
    def test_initialize_handshake(self):
        result = self.rpc("initialize", {
            "protocolVersion": PROTOCOL_VERSION, "capabilities": {},
            "clientInfo": {"name": "contract-test", "version": "1"},
        })["result"]
        self.assertEqual(PROTOCOL_VERSION, "2024-11-05")
        self.assertEqual(set(result), {"protocolVersion", "capabilities", "serverInfo", "instructions"})
        self.assertEqual(result["protocolVersion"], "2024-11-05")
        self.assertEqual(result["serverInfo"], {"name": SERVER_NAME, "version": __version__})
        self.assertEqual(SERVER_NAME, "poneglyph")
        self.assertEqual(result["capabilities"], {"tools": {"listChanged": False}})
        self.assertIsInstance(result["instructions"], str)

    def test_initialize_answers_supported_version_for_other_client_versions(self):
        for requested in ("2025-06-18", "2025-03-26", "1999-01-01"):
            with self.subTest(requested=requested):
                result = self.rpc("initialize", {
                    "protocolVersion": requested, "capabilities": {"roots": {}},
                    "clientInfo": {"name": "contract-test", "version": "1"},
                })["result"]
                self.assertEqual(result["protocolVersion"], "2024-11-05")

    def test_initialize_rejects_missing_or_invalid_required_fields(self):
        valid = {
            "protocolVersion": PROTOCOL_VERSION, "capabilities": {},
            "clientInfo": {"name": "contract-test", "version": "1"},
        }
        cases = {
            "no protocolVersion": {k: v for k, v in valid.items() if k != "protocolVersion"},
            "empty protocolVersion": {**valid, "protocolVersion": ""},
            "blank protocolVersion": {**valid, "protocolVersion": "  "},
            "numeric protocolVersion": {**valid, "protocolVersion": 20241105},
            "no capabilities": {k: v for k, v in valid.items() if k != "capabilities"},
            "null capabilities": {**valid, "capabilities": None},
            "array capabilities": {**valid, "capabilities": []},
            "no clientInfo": {k: v for k, v in valid.items() if k != "clientInfo"},
            "string clientInfo": {**valid, "clientInfo": "contract-test"},
            "no clientInfo.name": {**valid, "clientInfo": {"version": "1"}},
            "empty clientInfo.name": {**valid, "clientInfo": {"name": "", "version": "1"}},
            "no clientInfo.version": {**valid, "clientInfo": {"name": "contract-test"}},
            "numeric clientInfo.version": {**valid, "clientInfo": {"name": "contract-test", "version": 1}},
        }
        for label, params in cases.items():
            with self.subTest(case=label):
                self.assertEqual(self.rpc_error("initialize", params)["code"], INVALID_PARAMS)

    def test_ping_and_unknown_method(self):
        self.assertEqual(self.rpc("ping", {})["result"], {})
        self.assertEqual(self.rpc_error("resources/list", {})["code"], METHOD_NOT_FOUND)

    # -- tools/list ------------------------------------------------------
    def test_input_schemas_match_reference_exactly(self):
        tools = {tool["name"]: tool for tool in self.rpc("tools/list", {})["result"]["tools"]}
        self.assertEqual(set(tools), set(REFERENCE_INPUT_SCHEMAS))
        for name, reference in REFERENCE_INPUT_SCHEMAS.items():
            with self.subTest(tool=name):
                self.assertEqual(set(tools[name]), {"name", "description", "inputSchema", "annotations"})
                self.assertEqual(tools[name]["annotations"], {  # else a host counts a tool as one that may change something
                    "readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
                self.assertEqual(tools[name]["inputSchema"], reference)
                self.assertIsInstance(tools[name]["description"], str)
                self.assertTrue(tools[name]["description"].strip())

    # -- successful payloads ---------------------------------------------
    def test_list_payload_shape_order_and_paging(self):
        listed = self.payload("skill_list", {"limit": 100})
        self.assertEqual(set(listed), BROWSE_KEYS)
        self.assertEqual(listed["open_tool"], "skill_open")
        self.assertEqual(listed["offset"], 0)
        self.assertRegex(listed["catalog_fingerprint"], r"\A[0-9a-f]{64}\Z")
        ids = [skill["id"] for skill in listed["skills"]]
        self.assertEqual(ids, sorted(ids))
        for skill in listed["skills"]:
            self.assertEqual(set(skill), SUMMARY_KEYS)

        first = self.payload("skill_list", {"limit": 1})
        self.assertEqual(len(first["skills"]), 1)
        self.assertEqual(first["total"], listed["total"])
        self.assertEqual(first["catalog_fingerprint"], listed["catalog_fingerprint"])
        self.assertEqual(first["next_offset"], 1 if first["total"] > 1 else None)
        last = self.payload("skill_list", {"offset": first["total"] - 1})
        self.assertIsNone(last["next_offset"])
        beyond_thousand = self.payload("skill_list", {"offset": 1001, "limit": 10})
        self.assertEqual(beyond_thousand["offset"], 1001)
        self.assertEqual(beyond_thousand["total"], listed["total"])
        at_max = self.payload("skill_list", {"offset": 5000, "limit": 10})
        self.assertEqual((at_max["skills"], at_max["offset"], at_max["next_offset"]), ([], 5000, None))

    def test_list_tag_filter_is_case_insensitive_and_fixture_summary_shape(self):
        listed = self.payload("skill_list", {"tags": [FIXTURE_TAG.upper(), "Testing"]})
        self.assertEqual(listed["total"], 1)
        self.assertEqual(listed["skills"], [{
            "id": FIXTURE_ID, "name": FIXTURE_ID,
            "description": f"Fixture skill for the MCP contract tests ({FIXTURE_TERM}).",
            "version": "1.0.0", "tags": [FIXTURE_TAG, "testing"], "requires": ["code-reading"],
            "example_task": None, "fingerprint": listed["skills"][0]["fingerprint"],
        }])
        self.assertRegex(listed["skills"][0]["fingerprint"], r"\A[0-9a-f]{64}\Z")
        none = self.payload("skill_list", {"tags": [FIXTURE_TAG, "no-such-tag-anywhere"]})
        self.assertEqual((none["skills"], none["total"], none["next_offset"]), ([], 0, None))

    def test_find_gives_a_short_list_and_nothing_else(self):
        found = self.payload("skill_find", {"query": FIXTURE_TERM})
        self.assertEqual(list(found), ["skills", "good_match", "next"])
        self.assertEqual(found["skills"][0], {
            "id": FIXTURE_ID, "summary": f"Fixture skill for the MCP contract tests ({FIXTURE_TERM})."})
        self.assertIs(found["good_match"], True)
        self.assertIn("skill_open", found["next"])
        broad = self.payload("skill_find", {"query": "website design"})
        self.assertEqual(len(broad["skills"]), 8)
        self.assertEqual(len(self.payload("skill_find", {"query": "website design", "limit": 2})["skills"]), 2)
        self.assertLess(len(json.dumps(broad)), 5000)  # an agent reads the whole answer
        # "check" is there only for a skill that was checked, and never says that one was not.
        checked = self.payload("skill_find", {"query": "password hashing"})["skills"][0]
        self.assertEqual((checked["id"], checked["check"]), ("store-and-verify-passwords", "checked against sources"))
        self.assertLessEqual({s["check"] for s in broad["skills"] if "check" in s}, set(LEVELS.values()))
        # Without a good match the closest skills still come, and the answer says so.
        weak = self.payload("skill_find", {"query": "book a table for two"})
        self.assertIs(weak["good_match"], False)
        self.assertEqual(len(weak["skills"]), 8)
        self.assertTrue(weak["next"].startswith("Nothing matches these words well"))
        nothing = self.payload("skill_find", {"query": "zzqxjv"})
        self.assertEqual((nothing["skills"], nothing["good_match"]), ([], False))

    def test_search_payload_shape_and_order(self):
        found = self.payload("skill_search", {"query": FIXTURE_TERM})
        # "variants" is optional and additive (docs/variants.md), appended after the old fields
        self.assertEqual(set(found) - {"variants"}, BROWSE_KEYS | {"confident"})
        if "variants" in found:
            self.assertEqual(list(found)[-1], "variants")
        hits = {hit["id"]: hit for hit in found["skills"]}
        self.assertIn(FIXTURE_ID, hits)
        self.assertEqual(set(hits[FIXTURE_ID]), SEARCH_HIT_KEYS)  # the fixture skill has no variant
        self.assertIn(FIXTURE_TERM, hits[FIXTURE_ID]["matched_terms"])
        self.assertIsInstance(hits[FIXTURE_ID]["score"], int)

        broad = self.payload("skill_search", {"query": f"website design testing {FIXTURE_TERM}", "limit": 100})
        for hit in broad["skills"]:
            # "variant" is optional and additive (docs/variants.md), appended after the old fields
            self.assertEqual(set(hit) - {"variant"}, SEARCH_HIT_KEYS)
            if "variant" in hit:
                self.assertEqual(list(hit)[-1], "variant")
                self.assertEqual(set(hit["variant"]), {"family", "name", "default"})
        # Sorted by score; equal scores are ordered by coverage, then id (B6).
        scores = [hit["score"] for hit in broad["skills"]]
        self.assertEqual(scores, sorted(scores, reverse=True))
        again = self.payload("skill_search", {"query": f"website design testing {FIXTURE_TERM}", "limit": 100})
        self.assertEqual([hit["id"] for hit in again["skills"]], [hit["id"] for hit in broad["skills"]])

    def test_open_skill_payload(self):
        fingerprint = self.payload("skill_search", {"query": FIXTURE_TERM, "tags": [FIXTURE_TAG]})["skills"][0]["fingerprint"]
        opened = self.payload("skill_open", {"id": FIXTURE_ID, "fingerprint": fingerprint})
        self.assertEqual(set(opened), OPEN_SKILL_KEYS)
        self.assertEqual(opened["fingerprint"], fingerprint)
        self.assertEqual(opened["encoding"], "utf-8")
        self.assertEqual(opened["content"], FIXTURE_SKILL_MD)
        self.assertIsNone(opened["compatibility"])
        self.assertIsNone(opened["example_task"])
        self.assertEqual(opened["metadata"]["version"], "1.0.0")
        self.assertIsInstance(opened["usage"], str)
        expected_resources = sorted([
            (FIXTURE_TEXT_PATH, FIXTURE_TEXT.encode("utf-8")),
            (FIXTURE_BINARY_PATH, FIXTURE_BINARY),
        ])
        self.assertEqual(opened["resources"], [
            {"path": path, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
            for path, raw in expected_resources
        ])

    def test_open_text_resource_is_utf8_and_binary_resource_is_base64(self):
        fingerprint = self.fixture_fingerprint()
        text = self.payload("skill_open", {"id": FIXTURE_ID, "fingerprint": fingerprint, "resource": FIXTURE_TEXT_PATH})
        self.assertEqual(set(text), OPEN_RESOURCE_KEYS)
        self.assertEqual((text["resource"], text["encoding"], text["content"]),
                         (FIXTURE_TEXT_PATH, "utf-8", FIXTURE_TEXT))

        binary = self.payload("skill_open", {"id": FIXTURE_ID, "resource": FIXTURE_BINARY_PATH})
        self.assertEqual(set(binary), OPEN_RESOURCE_KEYS)
        self.assertEqual((binary["resource"], binary["encoding"]), (FIXTURE_BINARY_PATH, "base64"))
        self.assertEqual(base64.b64decode(binary["content"], validate=True), FIXTURE_BINARY)

    # -- errors ----------------------------------------------------------
    def test_caller_errors_are_plain_text_tool_results(self):
        cases = [
            ("skill_find", {}, "query is required"),
            ("skill_find", {"query": "x", "tags": ["a"]}, "unknown skill tool argument"),
            ("skill_find", {"query": "!!! ---"}, "query must contain a word or number"),
            ("skill_find", {"query": "q" * 1001}, "query must contain 1..1000 characters"),
            ("skill_find", {"query": "x", "limit": 21}, "limit must be an integer from 1 to 20"),
            ("skill_search", {}, "query is required"),
            ("skill_search", {"query": None}, "query is required"),
            ("skill_open", {}, "id is required"),
            ("skill_open", {"id": "missing-skill"}, "unknown skill"),
            ("skill_open", {"id": "Not A Name"}, "id must be a valid skill name"),
            ("skill_list", {"unknown": 1}, "unknown skill tool argument"),
            ("skill_list", {"limit": 0}, "limit must be an integer from 1 to 100"),
            ("skill_list", {"limit": 101}, "limit must be an integer from 1 to 100"),
            ("skill_list", {"limit": "5"}, "limit must be an integer from 1 to 100"),
            ("skill_list", {"offset": 5001}, "offset must be an integer from 0 to 5000"),
            ("skill_list", {"limit": None}, "limit cannot be null"),
            ("skill_search", {"query": FIXTURE_TERM, "tags": None}, "tags cannot be null"),
            ("skill_open", {"id": FIXTURE_ID, "fingerprint": None}, "fingerprint cannot be null"),
            ("skill_open", {"id": FIXTURE_ID, "resource": None}, "resource cannot be null"),
            ("skill_list", {"tags": [""]}, "tags must be an array"),
            ("skill_list", {"tags": ["x" * 101]}, "tags must be an array"),
            ("skill_list", {"tags": ["t"] * 21}, "tags must be an array"),
            ("skill_search", {"query": "!!! ---"}, "query must contain a word or number"),
            ("skill_search", {"query": "q" * 1001}, "query must contain 1..1000 characters"),
            ("skill_open", {"id": FIXTURE_ID, "fingerprint": "ABC"}, "fingerprint must be a lowercase SHA-256 hash"),
            ("skill_open", {"id": FIXTURE_ID, "resource": "SKILL.md"}, "resource must be an exact path"),
            ("skill_open", {"id": FIXTURE_ID, "resource": "references/missing.md"}, "resource must be an exact path"),
        ]
        for name, arguments, message in cases:
            with self.subTest(tool=name, arguments=arguments):
                self.assertIn(message, self.tool_error(name, arguments))

    def test_stale_fingerprint_is_rejected(self):
        stale = "0" * 64
        self.assertNotEqual(stale, self.fixture_fingerprint())
        for arguments in ({"id": FIXTURE_ID, "fingerprint": stale},
                          {"id": FIXTURE_ID, "fingerprint": stale, "resource": FIXTURE_TEXT_PATH}):
            with self.subTest(arguments=arguments):
                self.assertIn("skill changed", self.tool_error("skill_open", arguments))

    def test_catalog_load_failure_fails_every_tool_call(self):
        broken = self.tmp / "broken"
        (broken / "bad-skill").mkdir(parents=True)
        (broken / "bad-skill" / "SKILL.md").write_bytes(b"no frontmatter\n")
        self.use_skill_roots(self.root, broken)
        for name, arguments in [("skill_list", {}), ("skill_search", {"query": FIXTURE_TERM}),
                                ("skill_find", {"query": FIXTURE_TERM}), ("skill_open", {"id": FIXTURE_ID})]:
            with self.subTest(tool=name):
                self.assertIn("bad-skill", self.tool_error(name, arguments))
        self.assertEqual(len(self.rpc("tools/list", {})["result"]["tools"]), 4)

    def test_protocol_level_errors(self):
        self.assertEqual(INVALID_PARAMS, -32602)
        cases = {
            "unknown tool": {"name": "brain_search", "arguments": {}},
            "missing name": {"arguments": {}},
            "empty name": {"name": "", "arguments": {}},
            "array arguments": {"name": "skill_list", "arguments": []},
            "null arguments": {"name": "skill_list", "arguments": None},
            "string arguments": {"name": "skill_open", "arguments": "design-websites"},
        }
        for label, params in cases.items():
            with self.subTest(case=label):
                self.assertEqual(self.rpc_error("tools/call", params)["code"], INVALID_PARAMS)
        self.assertEqual(self.server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": []})["error"]["code"],
                         INVALID_PARAMS)
        self.assertEqual(self.server.handle({"jsonrpc": "1.0", "id": 1, "method": "ping"})["error"]["code"],
                         INVALID_REQUEST)
        output = io.StringIO()
        self.server.run(stdin=io.StringIO("{not json\n"), stdout=output)
        self.assertEqual(json.loads(output.getvalue())["error"]["code"], PARSE_ERROR)

    # -- anchors ---------------------------------------------------------
    def test_anchor_skills_are_bundled_and_openable(self):
        bundled = load_skill_catalog([BUNDLED_SKILLS])
        for skill_id in ANCHOR_SKILLS:
            with self.subTest(skill=skill_id):
                opened = self.payload("skill_open", {"id": skill_id})
                self.assertEqual(opened["id"], skill_id)
                self.assertTrue(opened["content"].strip())
                self.assertEqual(bundled.open(skill_id)["fingerprint"], opened["fingerprint"])
                again = self.payload("skill_open", {"id": skill_id, "fingerprint": opened["fingerprint"]})
                self.assertEqual(again["content"], opened["content"])


if __name__ == "__main__":
    unittest.main()
