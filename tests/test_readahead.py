"""Skills and index entries are read with several threads; the outcome is the same as one after the other."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import index, library, readahead  # noqa: E402
from poneglyph.sources import adhoc_source  # noqa: E402

GOOD = '---\nname: {name}\ndescription: "Use this for {name}."\nmetadata:\n  version: "1.0.0"\n---\n\n# {name}\n\nBody.\n'


class SameOutcome(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.root = self.base / "one"
        for number in range(60):
            self.skill(self.root, f"skill-{number:02}")
        (self.root / "README.md").write_bytes(b"no skill\n")
        (self.root / ".hidden").mkdir()
        (self.root / "notes").mkdir()

    def skill(self, root: Path, name: str, text: str = GOOD) -> Path:
        (root / name).mkdir(parents=True, exist_ok=True)
        path = root / name / "SKILL.md"
        path.write_bytes(text.format(name=name).encode())
        return path

    def both(self, action):
        """The outcome of action without and with threads."""
        outcomes = []
        for few in (10_000, 2):
            with patch.object(readahead, "FEW", few):
                try:
                    outcomes.append(action())
                except Exception as error:
                    outcomes.append((type(error), str(error), repr(error.__cause__)))
            self.assertEqual([t.name for t in threading.enumerate() if "ThreadPool" in t.name], [])
        return outcomes

    def break_some(self):
        self.skill(self.root, "skill-20", "no frontmatter\n")
        self.skill(self.root, "skill-07", GOOD.replace("{name}", "another-name"))
        (self.root / "skill-41" / "extra.md").write_bytes(b"not declared\n")
        (self.root / "skill-33" / "SKILL.md").unlink()
        (self.root / "skill-33" / "SKILL.md").mkdir()

    def test_a_good_root(self):
        serial, threaded = self.both(lambda: [(s.id, s.fingerprint) for s in library._scan_roots([self.root], None)])
        self.assertEqual(len(serial), 60)
        self.assertEqual(serial, threaded)

    def test_several_broken_packages(self):
        self.break_some()
        serial, threaded = self.both(lambda: library.validate_skill_roots([self.root]))
        self.assertEqual([item["skill"] for item in serial["errors"]], ["skill-07", "skill-20", "skill-33", "skill-41"])
        self.assertEqual(serial, threaded)
        serial, threaded = self.both(lambda: library.load_skill_catalog([self.root]))
        self.assertIs(serial[0], library.SkillError)
        self.assertTrue(serial[1].startswith("skill-07: "), serial)
        self.assertEqual(serial, threaded)

    def test_an_unreadable_package(self):
        real = library._capture_package

        def capture(directory):
            if directory.name in ("skill-12", "skill-30"):
                raise PermissionError(13, "Permission denied", str(directory))
            return real(directory)
        with patch.object(library, "_capture_package", capture):
            serial, threaded = self.both(lambda: library.validate_skill_roots([self.root]))
            self.assertEqual([item["skill"] for item in serial["errors"]], ["skill-12", "skill-30"])
            self.assertEqual(serial, threaded)
            serial, threaded = self.both(lambda: library.load_skill_catalog([self.root]))
            self.assertIn("cannot read skill root", serial[1])
            self.assertEqual(serial, threaded)

    def test_duplicate_ids_in_two_roots(self):
        other = self.base / "two"
        for name in ("skill-05", "skill-50"):
            self.skill(other, name)
        serial, threaded = self.both(lambda: library.validate_skill_roots([self.root, other]))
        self.assertEqual([item["skill"] for item in serial["errors"]], ["skill-05", "skill-50"])
        self.assertEqual(serial, threaded)
        serial, threaded = self.both(lambda: library.load_skill_catalog([self.root, other]))
        self.assertIn("duplicate skill id", serial[1])
        self.assertEqual(serial, threaded)

    def test_too_many_skills(self):
        self.skill(self.root, "skill-09", "no frontmatter\n")  # collected before the limit is met
        with patch.object(library, "MAX_SKILLS", 30):
            serial, threaded = self.both(lambda: library.validate_skill_roots([self.root]))
        self.assertEqual(serial[1], "too many skills")
        self.assertEqual(serial, threaded)

    def test_the_index(self):
        real = Path.read_bytes

        def read_bytes(path):
            if path.parent.name == "skill-25":
                raise PermissionError(13, "Permission denied", str(path))
            return real(path)

        def build():
            payload = index.build_index([adhoc_source(str(self.root))], write=False)
            return {key: value for key, value in payload.items() if key != "built"}
        with patch.object(Path, "read_bytes", read_bytes):
            serial, threaded = self.both(build)
        self.assertEqual(len(serial["problems"]), 1)
        self.assertGreaterEqual(len(serial["entries"]), 59)
        self.assertEqual(serial, threaded)


class ReadAhead(unittest.TestCase):
    def test_an_item_listed_twice_gives_its_result_twice(self):
        items = [*range(40), 7]
        with readahead.read_ahead(lambda n: n * 2, items) as result:
            self.assertEqual([result(n) for n in items], [n * 2 for n in items])

    def test_work_nobody_asks_for_is_dropped_and_threads_end(self):
        done = []
        with self.assertRaises(KeyError):
            with readahead.read_ahead(done.append, range(50_000)) as result:
                result(0)
                raise KeyError("caller gave up")
        self.assertLess(len(done), 50_000)
        self.assertFalse([t for t in threading.enumerate() if "ThreadPool" in t.name])

    def test_start_up_does_not_import_thread_pools(self):
        code = "import sys, poneglyph.cli, poneglyph.index, poneglyph.library; print('concurrent.futures' in sys.modules)"
        src = str(Path(__file__).resolve().parents[1] / "src")
        out = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {src!r}); {code}"],
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(out.strip(), "False")


if __name__ == "__main__":
    unittest.main()
