"""verify_server requires skill_list/skill_search/skill_open and tolerates extra tools."""

from __future__ import annotations

import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.mcp.__main__ import build_server
from poneglyph.setup import config

REQUIRED = ("skill_list", "skill_search", "skill_open")
EXTRA_TOOL = {
    "name": "skill_stats",
    "description": "Hypothetical additive tool.",
    "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
}


class VerifyServerToolProfileTests(unittest.TestCase):
    """Drive verify_server against the real in-process server with edited tools/list."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name) / "skills"
        skill = root / "verify-fixture"
        skill.mkdir(parents=True)
        (skill / "SKILL.md").write_text(
            "---\nname: verify-fixture\ndescription: Verify setup tool profiles.\n"
            'metadata:\n  version: "1.0.0"\n  tags: "fixture"\n---\n\n# Verify fixture\n',
            encoding="utf-8",
        )
        environment = patch.dict(os.environ, {
            "PONEGLYPH_SKILL_ROOT": str(root),
            "PONEGLYPH_BRAIN_ROOT": "", "PONEGLYPH_BRAIN_STANDALONE": "",
        })
        environment.start()
        self.addCleanup(environment.stop)
        self.spec = config.build_launch_spec()

    def verify(self, edit_tools=None):
        server = build_server()
        seen = {}

        def fake_run_process(command, *, input_bytes=None, **_kwargs):
            seen["command"] = tuple(command)
            lines = []
            for raw in input_bytes.decode("utf-8").splitlines():
                response = server.handle(json.loads(raw))
                if response is None:
                    continue
                if response.get("id") == 2 and edit_tools is not None:
                    response["result"]["tools"] = edit_tools(response["result"]["tools"])
                lines.append(json.dumps(response))
            return config._CommandResult(0, "\n".join(lines) + "\n", "")

        with patch.object(config, "_run_process", side_effect=fake_run_process):
            config.verify_server(self.spec)
        self.assertEqual(seen["command"], (self.spec.command, *self.spec.args))

    def test_exact_required_tools_pass(self):
        self.verify()

    def test_additional_tools_are_accepted(self):
        self.verify(lambda tools: [*tools, dict(EXTRA_TOOL)])
        self.verify(lambda tools: [dict(EXTRA_TOOL), *tools, {"name": "other_tool", "inputSchema": {}}])

    def test_missing_required_tool_is_rejected(self):
        for name in REQUIRED:
            with self.subTest(missing=name):
                with self.assertRaisesRegex(config.SetupError, "missing " + name):
                    self.verify(lambda tools, name=name: [
                        tool for tool in tools if tool["name"] != name
                    ] + [dict(EXTRA_TOOL)])

    def test_missing_tools_are_all_reported(self):
        with self.assertRaisesRegex(
            config.SetupError, "skill_list, skill_open, skill_search .*missing skill_open, skill_search"
        ):
            self.verify(lambda tools: [tool for tool in tools if tool["name"] == "skill_list"])

    def test_required_tool_without_input_schema_is_rejected(self):
        def strip_schema(tools):
            edited = [dict(tool) for tool in tools]
            for tool in edited:
                if tool["name"] == "skill_search":
                    del tool["inputSchema"]
            return edited

        with self.assertRaisesRegex(config.SetupError, "no input schema for skill_search"):
            self.verify(strip_schema)

    def test_duplicate_required_tool_is_rejected(self):
        with self.assertRaisesRegex(config.SetupError, "listed more than once: skill_open"):
            self.verify(lambda tools: [*tools, next(t for t in tools if t["name"] == "skill_open")])

    def test_extra_tool_does_not_hide_failed_skill_list(self):
        Path(os.environ["PONEGLYPH_SKILL_ROOT"], "verify-fixture", "SKILL.md").write_text(
            "invalid", encoding="utf-8"
        )
        with self.assertRaisesRegex(config.SetupError, "skill_list"):
            self.verify(lambda tools: [*tools, dict(EXTRA_TOOL)])


if __name__ == "__main__":
    unittest.main()
