"""SkillService is the single code path behind the MCP tools and the CLI.

These tests pin that the service returns exactly the payloads and error texts
the MCP ``tools/call`` handlers return, and that the CLI JSON output is the
same payload, so adapters cannot drift apart.
"""

from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import cli
from poneglyph.mcp.__main__ import build_server
from poneglyph.library import OPERATIONS, SkillService, validate_arguments
from poneglyph.library import SkillError, load_skill_catalog

SKILL_ID = "service-fixture-skill"
RESOURCE = "references/notes.md"
SKILL_MD = (
    "---\n"
    f"name: {SKILL_ID}\n"
    'description: "Fixture skill for the service parity tests (zorbservicetoken)."\n'
    "metadata:\n"
    '  version: "1.2.3"\n'
    '  tags: "service-fixture, testing"\n'
    '  requires: "code-reading"\n'
    f'  resources: "{RESOURCE}"\n'
    "---\n\n"
    "# Service fixture\n\n"
    "## Method\n\nStep one.\n"
)
OTHER_MD = (
    "---\n"
    "name: other-fixture-skill\n"
    'description: "Second fixture skill (zorbservicetoken, unrelated)."\n'
    "metadata:\n"
    '  version: "0.1.0"\n'
    '  tags: "testing"\n'
    "---\n\n"
    "# Other\n"
)


def write_fixture(root: Path) -> None:
    directory = root / SKILL_ID
    (directory / "references").mkdir(parents=True)
    (directory / "SKILL.md").write_bytes(SKILL_MD.encode("utf-8"))
    (directory / RESOURCE).write_bytes("Notes: Größe ✓\n".encode("utf-8"))
    other = root / "other-fixture-skill"
    other.mkdir()
    (other / "SKILL.md").write_bytes(OTHER_MD.encode("utf-8"))


class ServiceParityTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "skills"
        write_fixture(self.root)
        env = patch.dict(os.environ, {"PONEGLYPH_SKILL_ROOT": str(self.root)})
        env.start()
        self.addCleanup(env.stop)
        self.server = build_server()
        self.service = SkillService()
        self._id = 0

    def mcp(self, operation, arguments):
        self._id += 1
        response = self.server.handle({
            "jsonrpc": "2.0", "id": self._id, "method": "tools/call",
            "params": {"name": OPERATIONS[operation], "arguments": arguments},
        })
        return response["result"]

    def cli_json(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = cli.main(argv)
        return code, out.getvalue(), err.getvalue()

    def fingerprint(self):
        return self.service.open(id=SKILL_ID)["fingerprint"]

    def success_cases(self):
        fingerprint = self.fingerprint()
        return [
            ("list", {}),
            ("list", {"limit": 1}),
            ("list", {"limit": 1, "offset": 1}),
            ("list", {"tags": ["service-fixture"]}),
            ("search", {"query": "zorbservicetoken"}),
            ("search", {"query": "zorbservicetoken", "tags": ["testing"], "limit": 5}),
            ("open", {"id": SKILL_ID}),
            ("open", {"id": SKILL_ID, "fingerprint": fingerprint}),
            ("open", {"id": SKILL_ID, "resource": RESOURCE}),
        ]

    def error_cases(self):
        return [
            ("list", {"query": "x"}),
            ("list", {"bogus": 1}),
            ("list", {"limit": None}),
            ("list", {"limit": 0}),
            ("list", {"offset": -1}),
            ("search", {}),
            ("search", {"query": None}),
            ("search", {"query": "x", "tags": None}),
            ("open", {}),
            ("open", {"id": None}),
            ("open", {"id": SKILL_ID, "fingerprint": None}),
            ("open", {"id": SKILL_ID, "query": "x"}),
            ("open", {"id": "missing-skill"}),
            ("open", {"id": SKILL_ID, "fingerprint": "0" * 64}),
            ("open", {"id": SKILL_ID, "resource": "references/absent.md"}),
        ]

    def test_service_payload_equals_mcp_text_byte_for_byte(self):
        for operation, arguments in self.success_cases():
            with self.subTest(operation=operation, arguments=arguments):
                result = self.mcp(operation, dict(arguments))
                self.assertIs(result["isError"], False, result["content"][0]["text"])
                expected = json.dumps(
                    self.service.call(operation, dict(arguments)),
                    indent=2, ensure_ascii=False, allow_nan=False,
                )
                self.assertEqual(result["content"][0]["text"], expected)

    def test_service_errors_equal_mcp_tool_errors(self):
        for operation, arguments in self.error_cases():
            with self.subTest(operation=operation, arguments=arguments):
                result = self.mcp(operation, dict(arguments))
                self.assertIs(result["isError"], True)
                with self.assertRaises(SkillError) as raised:
                    self.service.call(operation, dict(arguments))
                self.assertEqual(result["content"][0]["text"], str(raised.exception))

    def test_validation_messages_and_order(self):
        cases = [
            ("list", {"query": "x"}, "unknown skill tool argument"),
            ("open", {"tags": None}, "unknown skill tool argument"),
            ("search", {}, "query is required"),
            ("search", {"query": None}, "query is required"),
            ("open", {"fingerprint": "f"}, "id is required"),
            ("list", {"limit": None}, "limit cannot be null; omit optional arguments instead"),
            ("open", {"id": "a", "resource": None}, "resource cannot be null; omit optional arguments instead"),
        ]
        for operation, arguments, message in cases:
            with self.subTest(operation=operation, arguments=arguments):
                with self.assertRaises(SkillError) as raised:
                    validate_arguments(operation, arguments)
                self.assertEqual(str(raised.exception), message)

    def test_validation_runs_before_the_catalog_loads(self):
        loads = []
        service = SkillService(lambda: loads.append(1) or load_skill_catalog([self.root]))
        with self.assertRaises(SkillError):
            service.call("search", {})
        self.assertEqual(loads, [])
        service.call("list", {})
        self.assertEqual(loads, [1])

    def test_each_call_loads_a_fresh_catalog(self):
        loads = []
        service = SkillService(lambda: loads.append(1) or load_skill_catalog([self.root]))
        service.list()
        service.search(query="zorbservicetoken")
        service.open(id=SKILL_ID)
        self.assertEqual(len(loads), 3)

    def test_unknown_operation_is_a_programming_error(self):
        with self.assertRaises(ValueError):
            self.service.call("delete", {})

    def test_cli_json_is_the_service_payload(self):
        fingerprint = self.fingerprint()
        cases = [
            (["skills", "list", "--root", str(self.root)], "list", {}),
            (["skills", "list", "--root", str(self.root), "--limit", "1", "--offset", "1"],
             "list", {"limit": 1, "offset": 1}),
            (["skills", "search", "zorbservicetoken", "--root", str(self.root), "--tag", "testing"],
             "search", {"query": "zorbservicetoken", "tags": ["testing"]}),
            (["skills", "open", SKILL_ID, "--root", str(self.root), "--fingerprint", fingerprint],
             "open", {"id": SKILL_ID, "fingerprint": fingerprint}),
            (["skills", "open", SKILL_ID, "--root", str(self.root), "--resource", RESOURCE],
             "open", {"id": SKILL_ID, "resource": RESOURCE}),
        ]
        for argv, operation, arguments in cases:
            with self.subTest(argv=argv):
                code, out, err = self.cli_json(argv)
                self.assertEqual((code, err), (0, ""))
                rooted = SkillService(lambda: load_skill_catalog([self.root]))
                expected = json.dumps(rooted.call(operation, arguments),
                                      indent=2, ensure_ascii=False, allow_nan=False)
                self.assertEqual(out, expected + "\n")

    def test_cli_errors_keep_exit_code_and_text(self):
        code, out, err = self.cli_json(["skills", "open", "missing-skill", "--root", str(self.root)])
        self.assertEqual((code, out), (2, ""))
        with self.assertRaises(SkillError) as raised:
            self.service.call("open", {"id": "missing-skill"})
        self.assertEqual(err, f"error: {raised.exception}\n")

    def test_cli_markdown_open_is_unchanged(self):
        code, out, err = self.cli_json(
            ["skills", "open", SKILL_ID, "--root", str(self.root), "--format", "markdown"])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, SKILL_MD + "\n")


if __name__ == "__main__":
    unittest.main()
