"""Public skill browsing, package integrity, and portable adapter behavior."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.cli import main
from poneglyph.mcp.__main__ import build_server
from poneglyph.mcp.core.server import McpServer
from poneglyph.mcp.skill_tools import SkillToolset
from poneglyph.library import BUNDLED_SKILLS, MAX_FILE_BYTES, SkillError, load_skill_catalog


def write_skill(root: Path, name: str = "test-skill") -> Path:
    directory = root / name
    (directory / "references").mkdir(parents=True)
    (directory / "SKILL.md").write_text(
        f'---\nname: {name}\ndescription: Diagnose lost updates in concurrent requests.\n'
        'metadata:\n  version: "1.0.0"\n  tags: "concurrency, debugging"\n'
        '  requires: "code-reading"\n  example-task: "Two writers overwrite a balance."\n'
        '  resources: "references/example.md"\n---\n\n'
        '# Lost updates\n\nCompare overlapping read/check/write operations.\n\n'
        '[Example](references/example.md)\n', encoding="utf-8",
    )
    (directory / "references/example.md").write_text("A reads; B reads; A writes; B writes.\n", encoding="utf-8")
    return directory


# Duplicate skills and the skills they were merged into; tests accept either while both exist.
IDEMPOTENCY_SKILLS = ("design-idempotent-operations", "design-idempotency-keys")
RACE_SKILLS = ("diagnose-race-conditions", "prevent-database-race-conditions")


class SkillCatalogTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.directory = write_skill(self.root)

    def load(self):
        return load_skill_catalog([self.root])

    def test_discovery_is_metadata_only_then_open_loads_one_resource(self):
        catalog = self.load()
        page = catalog.browse(query="concurrent lost updates")
        hit = page["skills"][0]
        self.assertEqual(hit["id"], "test-skill")
        self.assertNotIn("content", hit)
        self.assertNotIn("resources", hit)
        self.assertEqual(hit["requires"], ["code-reading"])
        opened = catalog.open(hit["id"], fingerprint=hit["fingerprint"])
        self.assertIn("Compare overlapping", opened["content"])
        self.assertNotIn("A reads; B reads", opened["content"])
        resource = catalog.open(hit["id"], fingerprint=hit["fingerprint"], resource=opened["resources"][0]["path"])
        self.assertEqual(resource["content"], (self.directory / "references/example.md").read_bytes().decode("utf-8"))

    def test_resource_change_invalidates_package_fingerprint(self):
        old = self.load()
        fingerprint = old.browse()["skills"][0]["fingerprint"]
        (self.directory / "references/example.md").write_text("Changed\n", encoding="utf-8")
        self.assertNotEqual(old.fingerprint, self.load().fingerprint)
        with self.assertRaisesRegex(SkillError, "changed since discovery"):
            self.load().open("test-skill", fingerprint=fingerprint, resource="references/example.md")
        # An already captured catalog is internally consistent.
        self.assertIn("A reads", old.open("test-skill", fingerprint=fingerprint, resource="references/example.md")["content"])

    def test_pagination_tags_and_empty_results(self):
        write_skill(self.root, "another-skill")
        catalog = self.load()
        first = catalog.browse(tags=["DEBUGGING"], limit=1)
        second = catalog.browse(limit=1, offset=first["next_offset"])
        self.assertEqual(first["total"], 2)
        self.assertEqual(first["skills"][0]["id"], "another-skill")
        self.assertEqual(second["skills"][0]["id"], "test-skill")
        self.assertIsNone(second["next_offset"])
        self.assertEqual(catalog.browse(tags=["unknown"])["skills"], [])
        self.assertEqual(catalog.browse(query="zzzzunmatched")["total"], 0)

    def test_invalid_requests_do_not_become_silent_defaults(self):
        for arguments in ({"limit": True}, {"limit": 0}, {"offset": -1},
                          {"query": " "}, {"query": "---"}, {"query": 42},
                          {"tags": "debugging"}, {"tags": [None]}):
            with self.subTest(arguments=arguments), self.assertRaises(SkillError):
                self.load().browse(**arguments)

    def test_open_rejects_unknown_ids_traversal_and_bad_fingerprints(self):
        catalog = self.load()
        for skill_id, kwargs in [("missing", {}), ("../test-skill", {}),
                                 ("test-skill", {"fingerprint": "bad"}),
                                 ("test-skill", {"resource": "../outside.md"}),
                                 ("test-skill", {"resource": "references\\example.md"}),
                                 ("test-skill", {"resource": ["references/example.md"]})]:
            with self.subTest(skill_id=skill_id, kwargs=kwargs), self.assertRaises(SkillError):
                catalog.open(skill_id, **kwargs)

    def test_metadata_and_resource_manifest_validation(self):
        path = self.directory / "SKILL.md"
        original = path.read_text(encoding="utf-8")
        variants = [
            original.replace('version: "1.0.0"', 'version: "latest"'),
            original.replace('name: test-skill', 'name: other'),
            original.replace('name: test-skill', 'name: test-skill\nname: test-skill'),
            original.replace('references/example.md"', 'references/missing.md"'),
            original.replace('resources: "references/example.md"', 'resources: "references/example.md, references/example.md"'),
            original.replace('  version:', '   version:'),
            original.replace('description: Diagnose lost updates in concurrent requests.', 'description: >\n  folded'),
            original[:original.index('# Lost updates')],
        ]
        for text in variants:
            with self.subTest(text=text):
                path.write_text(text, encoding="utf-8")
                with self.assertRaises(SkillError):
                    self.load()

    def test_extra_missing_and_oversized_resources_fail_validation(self):
        resource = self.directory / "references/example.md"
        resource.unlink()
        with self.assertRaisesRegex(SkillError, "resources"):
            self.load()
        resource.write_bytes(b"a" * (MAX_FILE_BYTES + 1))
        with self.assertRaisesRegex(SkillError, "exceeds"):
            self.load()
        resource.write_text("restored", encoding="utf-8")
        (self.directory / "undeclared.txt").write_text("extra", encoding="utf-8")
        with self.assertRaisesRegex(SkillError, "resources"):
            self.load()

    def test_python_caches_next_to_a_script_are_not_part_of_the_skill(self):
        # pip compiles a skill's scripts on install; the caches must not count as undeclared files.
        before = self.load().fingerprint
        cache = self.directory / "references/__pycache__"
        cache.mkdir()
        (cache / "example.cpython-310.pyc").write_bytes(b"\x00" * 64)
        (self.directory / "stale.pyc").write_bytes(b"\x00" * 64)
        self.assertEqual(self.load().fingerprint, before)

    def test_binary_resources_are_data_and_never_executed(self):
        (self.directory / "references/example.md").write_bytes(b"\xff\x00\xfe")
        opened = self.load().open("test-skill", resource="references/example.md")
        self.assertEqual(opened["encoding"], "base64")
        self.assertEqual(opened["content"], "/wD+")

    def test_symlink_resource_is_rejected(self):
        external = self.root / "outside.md"
        external.write_text("outside", encoding="utf-8")
        resource = self.directory / "references/example.md"
        resource.unlink()
        try:
            resource.symlink_to(external)
        except OSError:
            self.skipTest("creating symbolic links is unavailable on this host")
        with self.assertRaisesRegex(SkillError, "links"):
            self.load()

    def test_environment_adds_roots_and_explicit_roots_replace_defaults(self):
        with patch.dict(os.environ, {"PONEGLYPH_SKILL_ROOT": str(self.root)}):
            self.assertEqual(load_skill_catalog().browse()["total"], load_skill_catalog([BUNDLED_SKILLS]).browse()["total"] + 1)
            self.assertEqual(self.load().browse()["total"], 1)
        with self.assertRaises(SkillError):
            load_skill_catalog([self.root / "missing"])

    def test_duplicate_ids_across_roots_are_rejected(self):
        other_root = self.root / "other-root"
        write_skill(other_root)
        with self.assertRaisesRegex(SkillError, "duplicate skill id"):
            load_skill_catalog([self.root, other_root])
        self.assertEqual(load_skill_catalog([self.root, self.root]).browse()["total"], 1)


class SkillInterfaceTests(unittest.TestCase):
    def test_cli_list_search_open_reference_and_markdown(self):
        for args in (
            ["list"], ["search", "autofill label"], ["validate"],
            ["open", "build-floating-label-inputs"],
            ["open", "build-floating-label-inputs", "--resource", "references/state-matrix.md"],
        ):
            stdout = io.StringIO()
            with self.subTest(args=args), contextlib.redirect_stdout(stdout):
                code = main(["skills", *args, "--root", str(BUNDLED_SKILLS)])
            self.assertEqual(code, 0)
            self.assertIsInstance(json.loads(stdout.getvalue()), dict)
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = main(["skills", "open", "build-floating-label-inputs", "--format", "markdown", "--root", str(BUNDLED_SKILLS)])
        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue().rstrip(), (BUNDLED_SKILLS / "build-floating-label-inputs/SKILL.md").read_text(encoding="utf-8").rstrip())

    def test_cli_failures_are_nonzero_with_no_partial_json(self):
        for args in (["search", "test", "--limit", "0"], ["open", "missing"],
                     ["open", "build-floating-label-inputs", "--fingerprint", "0" * 64]):
            stdout, stderr = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = main(["skills", *args, "--root", str(BUNDLED_SKILLS)])
            self.assertEqual(code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("error:", stderr.getvalue())

    def test_mcp_matches_cli_and_returns_caller_errors(self):
        toolset = SkillToolset(lambda: load_skill_catalog([BUNDLED_SKILLS]))
        server = McpServer("test", "1", toolset.tools())
        def call(name, arguments):
            return server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": arguments}})["result"]
        response = call("skill_search", {"query": "idempotency key worker crashes"})
        self.assertFalse(response["isError"])
        hit = json.loads(response["content"][0]["text"])["skills"][0]
        self.assertIn(hit["id"], IDEMPOTENCY_SKILLS)
        opened = call("skill_open", {"id": hit["id"], "fingerprint": hit["fingerprint"]})
        self.assertFalse(opened["isError"])
        self.assertEqual(json.loads(opened["content"][0]["text"])["content"],
                         (BUNDLED_SKILLS / hit["id"] / "SKILL.md").read_bytes().decode("utf-8"))
        for name, args in [("skill_search", {}), ("skill_search", {"query": None}),
                           ("skill_list", {"limit": True}), ("skill_open", {"id": "missing"}),
                           ("skill_list", {"execute": True})]:
            with self.subTest(name=name, args=args):
                error = call(name, args)
                self.assertTrue(error["isError"])
                self.assertNotIn("internal error", error["content"][0]["text"])

    def test_server_registers_skills_without_loading_knowledge(self):
        with patch.dict(os.environ, {"PONEGLYPH_BRAIN_ROOT": "missing-knowledge-root", "PONEGLYPH_SKILL_ROOT": ""}):
            server = build_server()
            response = server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
            names = {tool["name"] for tool in response["result"]["tools"]}
            self.assertEqual(names, {"skill_find", "skill_open", "skill_search", "skill_list"})
            result = server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "skill_list"}})
            self.assertFalse(result["result"]["isError"])

    def test_bundled_skills_match_representative_tasks(self):
        catalog = load_skill_catalog([BUNDLED_SKILLS])
        # The two duplicate skills may already be merged into their replacements: accept either id.
        cases = {
            "build website landing page storefront": "design-websites",
            "responsive layout narrow mobile screens": "build-responsive-layouts",
            "polish typography spacing icons surfaces": "polish-web-interfaces",
            "dialog dropdown tooltip dismissal": "design-ui-interactions",
            "simultaneous checkouts overselling last inventory item": RACE_SKILLS,
            "concurrent requests lost updates double redemption": RACE_SKILLS,
            "idempotent": IDEMPOTENCY_SKILLS,
            "idempotency key worker crashes": IDEMPOTENCY_SKILLS,
            "label overlaps saved value after blur": "build-floating-label-inputs",
            "autofill form input reduced motion": "build-floating-label-inputs",
        }
        for query, expected in cases.items():
            with self.subTest(query=query):
                allowed = (expected,) if isinstance(expected, str) else expected
                self.assertIn(catalog.browse(query=query)["skills"][0]["id"], allowed)


if __name__ == "__main__":
    unittest.main()
