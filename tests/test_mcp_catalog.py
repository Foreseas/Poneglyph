"""The MCP server keeps the loaded catalog between calls, and every change of a file still shows at the next call."""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import library  # noqa: E402
from poneglyph.mcp import catalog as cache  # noqa: E402
from poneglyph.mcp.core.server import McpServer  # noqa: E402
from poneglyph.mcp.skill_tools import SkillToolset  # noqa: E402


def write_skill(root: Path, name: str, text: str = "Body.", resource: str | None = None) -> Path:
    folder = root / name
    folder.mkdir(parents=True, exist_ok=True)
    extra = ""
    if resource is not None:
        extra = '  resources: "notes.md"\n'
        (folder / "notes.md").write_bytes(resource.encode())
    (folder / "SKILL.md").write_bytes(
        f'---\nname: {name}\ndescription: "Use this for {name}."\nmetadata:\n  version: "1.0.0"\n{extra}---\n\n# {name}\n\n{text}\n'.encode())
    return folder


class KeptCatalog(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "skills"
        for name in ("alpha-skill", "beta-skill"):
            write_skill(self.root, name)
        for patcher in (patch.object(cache, "default_roots", lambda: [self.root]), patch.object(cache, "SETTLE_NS", 0)):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.loads = 0

        def load(roots):
            self.loads += 1
            return library.load_skill_catalog(roots)
        self.catalog = cache.CachedCatalog(load)

    def ids(self) -> list[str]:
        return [skill.id for skill in self.catalog().skills()]

    def test_unchanged_files_are_read_once(self):
        first = self.catalog()
        self.assertIs(self.catalog(), first)
        self.assertEqual(self.loads, 1)

    def test_changed_added_and_removed_skills_show_at_the_next_call(self):
        self.ids()
        write_skill(self.root, "alpha-skill", "Another text.")
        self.assertIn("Another text.", self.catalog().open("alpha-skill")["content"])
        write_skill(self.root, "gamma-skill", resource="one\n")
        self.assertEqual(self.ids(), ["alpha-skill", "beta-skill", "gamma-skill"])
        (self.root / "gamma-skill" / "notes.md").write_bytes(b"two, longer\n")
        self.assertEqual(self.catalog().open("gamma-skill", resource="notes.md")["content"], "two, longer\n")
        shutil.rmtree(self.root / "beta-skill")
        self.assertEqual(self.ids(), ["alpha-skill", "gamma-skill"])

    def test_same_size_with_another_time_counts_as_changed(self):
        write_skill(self.root, "alpha-skill", "aaaa")
        self.ids()
        path = self.root / "alpha-skill" / "SKILL.md"
        before = path.stat()
        write_skill(self.root, "alpha-skill", "bbbb")
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 1_000_000))
        self.assertEqual(path.stat().st_size, before.st_size)
        self.assertIn("bbbb", self.catalog().open("alpha-skill")["content"])

    def test_a_file_changed_a_moment_ago_is_not_trusted(self):
        with patch.object(cache, "SETTLE_NS", 3_600_000_000_000):
            self.ids()
            self.ids()
        self.assertEqual(self.loads, 2)

    def test_a_broken_skill_is_reported_until_it_is_mended(self):
        self.ids()
        (self.root / "bad-skill").mkdir()
        (self.root / "bad-skill" / "SKILL.md").write_bytes(b"no frontmatter\n")
        for _ in range(2):
            with self.assertRaisesRegex(library.SkillError, "bad-skill"):
                self.catalog()
        write_skill(self.root, "bad-skill")
        self.assertEqual(self.ids(), ["alpha-skill", "bad-skill", "beta-skill"])

    def test_a_missing_root_is_an_error_also_after_a_good_call(self):
        self.ids()
        shutil.rmtree(self.root)
        with self.assertRaises(library.SkillError):
            self.catalog()

    def test_a_folder_becomes_a_skill(self):
        (self.root / "notes").mkdir()
        (self.root / "notes" / "todo.txt").write_bytes(b"x")
        self.assertEqual(self.ids(), ["alpha-skill", "beta-skill"])
        write_skill(self.root, "other-skill")
        shutil.copy(self.root / "other-skill" / "SKILL.md", self.root / "notes" / "SKILL.md")
        with self.assertRaisesRegex(library.SkillError, "notes"):  # its folder and its name differ
            self.catalog()

    def test_a_link_turns_the_cache_off(self):
        try:
            (self.root / "linked").symlink_to(self.root / "nowhere", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("no right to create links")
        self.ids()
        self.ids()
        self.assertEqual(self.loads, 2)


class NextStep(unittest.TestCase):
    """What an agent reads when a call gave it nothing to work with."""

    @classmethod
    def setUpClass(cls):
        bundled = library.load_skill_catalog([library.BUNDLED_SKILLS])
        cls.server = McpServer("poneglyph", "0", SkillToolset(lambda: bundled).tools())

    def call(self, tool: str, arguments: dict) -> tuple[bool, str]:
        result = self.server.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                     "params": {"name": tool, "arguments": arguments}})["result"]
        return result["isError"], result["content"][0]["text"]

    def test_an_empty_list_does_not_speak_of_closest_skills(self):
        failed, text = self.call("skill_find", {"query": "zzqxjv"})
        found = json.loads(text)
        self.assertEqual((failed, list(found), found["skills"], found["good_match"]),
                         (False, ["skills", "good_match", "next"], [], False))
        self.assertNotIn("closest", found["next"])
        self.assertIn("No skill contains any of these words", found["next"])

    def test_a_wrong_id_names_similar_skills(self):
        for wrong, meant in {"csv-export": "export-csv-safely", "store-and-verify-pasword": "store-and-verify-passwords",
                             "library/store-and-verify-passwords": "store-and-verify-passwords"}.items():
            failed, text = self.call("skill_open", {"id": wrong})
            self.assertTrue(failed)
            self.assertIn("; similar skills: ", text)
            self.assertIn(meant, text)

    def test_no_suggestion_where_none_fits(self):
        for arguments in ({"id": "zzqxjv"}, {"id": 5}, {}, {"id": "export-csv-safely", "resource": "x.md"}):
            failed, text = self.call("skill_open", arguments)
            self.assertTrue(failed)
            self.assertNotIn("similar", text)

    def test_a_query_in_another_script_is_told_to_use_english(self):
        for query in ("密码 存储", "пароль"):
            failed, text = self.call("skill_find", {"query": query})
            self.assertTrue(failed)
            self.assertIn("English key words", text)
        self.assertEqual(self.call("skill_find", {"query": "!!!"}), (True, "query must contain a word or number"))
        self.assertFalse(self.call("skill_find", {"query": "пароль password"})[0])


if __name__ == "__main__":
    unittest.main()
