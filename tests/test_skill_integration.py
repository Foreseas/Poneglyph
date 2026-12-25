"""Exercise the agent interface across a real, long-lived MCP process."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.setup import config
from poneglyph.skills import BUNDLED_SKILLS, load_skill_catalog


class McpProcess:
    def __init__(self, directory: Path, skill_root: Path):
        spec = config.build_launch_spec()
        environment = dict(os.environ, PONEGLYPH_SKILL_ROOT=str(skill_root),
                           PONEGLYPH_BRAIN_ROOT="", PONEGLYPH_BRAIN_STANDALONE="")
        self.process = subprocess.Popen(
            [spec.command, *spec.args], cwd=directory, env=environment,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1,
        )
        self.responses = queue.Queue()
        self.next_id = 0
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        for line in self.process.stdout:
            self.responses.put(line)
        self.responses.put(None)

    def request(self, method, params):
        self.next_id += 1
        message = {"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params}
        self.process.stdin.write(json.dumps(message) + "\n")
        self.process.stdin.flush()
        try:
            line = self.responses.get(timeout=10)
        except queue.Empty as error:
            raise AssertionError(f"MCP timed out for {method}") from error
        if line is None:
            raise AssertionError(f"MCP exited unexpectedly: {self.process.poll()}")
        response = json.loads(line)
        if response.get("id") != self.next_id:
            raise AssertionError(f"unexpected MCP response: {response}")
        return response

    def tool(self, name, arguments):
        response = self.request("tools/call", {"name": name, "arguments": arguments})
        if "error" in response:
            raise AssertionError(response["error"])
        result = response["result"]
        text = result["content"][0]["text"]
        return result["isError"], text if result["isError"] else json.loads(text)

    def close(self):
        self.process.stdin.close()
        try:
            self.process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.process.kill()
            self.process.wait(timeout=5)
        self.reader.join(timeout=5)
        self.process.stdout.close()
        self.process.stderr.close()


def make_fixture(root: Path) -> Path:
    directory = root / "integration-fixture"
    (directory / "references").mkdir(parents=True)
    (directory / "SKILL.md").write_text(
        '---\nname: integration-fixture\ndescription: Inspect a zephyrquartz fixture.\n'
        'metadata:\n  version: "1.0.0"\n  tags: "fixture"\n'
        '  resources: "references/detail.md"\n---\n\n'
        '# Fixture knowledge\n\nCompare the input with the expected output.\n',
        encoding="utf-8",
    )
    (directory / "references/detail.md").write_text("Private reference depth: café Δ.\n", encoding="utf-8")
    return directory


class SkillProcessTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.root = self.directory / "skills"
        self.root.mkdir()
        self.bundled_count = load_skill_catalog([BUNDLED_SKILLS]).browse()["total"]
        self.fixture = make_fixture(self.root)
        self.client = McpProcess(self.directory, self.root)
        self.addCleanup(self.client.close)
        response = self.client.request("initialize", {
            "protocolVersion": "2024-11-05", "capabilities": {},
            "clientInfo": {"name": "skill-integration-tests", "version": "1"},
        })
        self.assertEqual(response["result"]["serverInfo"]["name"], "poneglyph")
        self.assertEqual(response["result"]["instructions"], config.RETRIEVAL_POLICY)

    def success(self, name, arguments):
        is_error, payload = self.client.tool(name, arguments)
        self.assertFalse(is_error, payload)
        return payload

    def test_agent_discovers_opens_and_reads_each_bundled_skill(self):
        cases = {
            "build website landing page storefront": "design-websites",
            "responsive layout narrow mobile screens": "build-responsive-layouts",
            "polish typography spacing icons surfaces": "polish-web-interfaces",
            "dialog dropdown tooltip dismissal": "design-ui-interactions",
            "concurrent checkout overselling inventory": ("diagnose-race-conditions", "prevent-database-race-conditions"),
            "idempotency key worker crashes": ("design-idempotent-operations", "design-idempotency-keys"),
            "autofill label overlaps value": "build-floating-label-inputs",
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                page = self.success("skill_search", {"query": query})
                hit = page["skills"][0]
                allowed = (expected,) if isinstance(expected, str) else expected
                self.assertIn(hit["id"], allowed)
                self.assertNotIn("content", hit)
                opened = self.success("skill_open", {"id": hit["id"], "fingerprint": hit["fingerprint"]})
                self.assertEqual(opened["content"], (BUNDLED_SKILLS / hit["id"] / "SKILL.md").read_bytes().decode("utf-8"))
                for resource in opened["resources"]:
                    loaded = self.success("skill_open", {
                        "id": hit["id"], "fingerprint": hit["fingerprint"], "resource": resource["path"],
                    })
                    raw = loaded["content"].encode("utf-8")
                    self.assertEqual(hashlib.sha256(raw).hexdigest(), resource["sha256"])
                    self.assertEqual(len(raw), resource["bytes"])

    def test_pagination_and_tags_cover_every_skill_once(self):
        ids, offset = [], 0
        while offset is not None:
            page = self.success("skill_list", {"limit": 50, "offset": offset})  # every call reads the whole library
            ids.extend(skill["id"] for skill in page["skills"])
            offset = page["next_offset"]
        total = self.bundled_count + 1
        self.assertEqual(len(ids), total)
        self.assertEqual(len(set(ids)), total)
        for offset in (0, 1, total - 2, total - 1):  # the smallest pages, at both ends
            page = self.success("skill_list", {"limit": 1, "offset": offset})
            self.assertEqual([skill["id"] for skill in page["skills"]], [ids[offset]])
            self.assertEqual(page["next_offset"], offset + 1 if offset + 1 < total else None)
        page = self.success("skill_list", {"tags": ["fixture"]})
        self.assertEqual([skill["id"] for skill in page["skills"]], ["integration-fixture"])
        self.assertEqual(self.success("skill_search", {"query": "qzxvnonexistent"})["skills"], [])

    def test_live_reference_changes_reject_stale_fingerprints_and_recover(self):
        hit = self.success("skill_search", {"query": "zephyrquartz"})["skills"][0]
        path = self.fixture / "references/detail.md"
        path.write_text("Updated knowledge ✓", encoding="utf-8")
        for resource in (None, "references/detail.md"):
            args = {"id": hit["id"], "fingerprint": hit["fingerprint"]}
            if resource:
                args["resource"] = resource
            is_error, message = self.client.tool("skill_open", args)
            self.assertTrue(is_error)
            self.assertIn("changed since discovery", message)
        fresh = self.success("skill_search", {"query": "zephyrquartz"})["skills"][0]
        self.assertNotEqual(hit["fingerprint"], fresh["fingerprint"])
        result = self.success("skill_open", {"id": fresh["id"], "fingerprint": fresh["fingerprint"], "resource": "references/detail.md"})
        self.assertEqual(result["content"], "Updated knowledge ✓")

    def test_invalid_package_recovers_without_restart(self):
        path = self.fixture / "SKILL.md"
        original = path.read_bytes()
        path.write_bytes(b"invalid frontmatter")
        is_error, message = self.client.tool("skill_list", {})
        self.assertTrue(is_error)
        self.assertNotIn("internal error", message)
        path.write_bytes(original)
        self.assertEqual(self.success("skill_list", {})["total"], self.bundled_count + 1)
        self.assertEqual(self.fixture.resolve().parent, self.root.resolve())
        shutil.rmtree(self.fixture)
        self.assertEqual(self.success("skill_list", {})["total"], self.bundled_count)
        self.assertTrue(self.client.tool("skill_open", {"id": "integration-fixture"})[0])

    def test_malformed_requests_are_errors_and_do_not_stop_server(self):
        cases = [
            ("skill_search", {"query": None}), ("skill_search", {"query": {}}),
            ("skill_list", {"limit": True}), ("skill_list", {"offset": -1}),
            ("skill_list", {"tags": None}), ("skill_list", {"tags": [42]}),
            ("skill_open", {"id": "integration-fixture", "fingerprint": None}),
            ("skill_open", {"id": "integration-fixture", "resource": None}),
            ("skill_open", {"id": "integration-fixture", "resource": "../outside.txt"}),
        ]
        for name, arguments in cases:
            with self.subTest(name=name, arguments=arguments):
                is_error, message = self.client.tool(name, arguments)
                self.assertTrue(is_error, message)
                self.assertNotIn("internal error", message)
        self.assertEqual(self.success("skill_list", {})["total"], self.bundled_count + 1)

    def test_malformed_rpc_is_rejected_and_server_survives(self):
        response = self.client.request("tools/call", {"name": "skill_list", "arguments": []})
        self.assertEqual(response["error"]["code"], -32602)
        self.assertEqual(self.success("skill_list", {})["total"], self.bundled_count + 1)

    def test_setup_verifies_skill_catalog(self):
        spec = config.build_launch_spec()
        with patch.dict(os.environ, {"PONEGLYPH_SKILL_ROOT": str(self.root),
                                    "PONEGLYPH_BRAIN_ROOT": "", "PONEGLYPH_BRAIN_STANDALONE": ""}):
            config.verify_server(spec)
            (self.fixture / "SKILL.md").write_text("invalid", encoding="utf-8")
            with self.assertRaisesRegex(config.SetupError, "skill"):
                config.verify_server(spec)


if __name__ == "__main__":
    unittest.main()
