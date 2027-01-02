"""Direct unit tests for small helpers and argument checks in poneglyph.library."""

from __future__ import annotations

import errno
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.find import MAX_CHOICES  # noqa: E402
from poneglyph.index import lexicon  # noqa: E402
from poneglyph.library import (  # noqa: E402
    MAX_OFFSET, OPERATIONS, SkillError, _csv, _distinctly_german, _fingerprint,
    _is_package_candidate, _os_reason, _prefer_multilingual_for_german,
    _weak_mcp_hit, load_package, load_skill_catalog, validate_arguments,
)
from poneglyph.mcp.skill_tools import tool_definitions  # noqa: E402

MINIMAL_SKILL = (
    "---\nname: {name}\ndescription: \"Tiny fixture skill.\"\n"
    "metadata:\n  version: \"1.0.0\"\n---\n\n# Tiny\n\nDo the work.\n"
)


class _Words:
    """Tiny stand-in for the lexicon object _distinctly_german reads."""

    def __init__(self, german, translations):
        self.german = set(german)
        self._translations = {key: set(values) for key, values in translations.items()}

    def translate(self, token):
        return set(self._translations.get(token, ()))


def write_minimal(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "SKILL.md").write_text(MINIMAL_SKILL.format(name=directory.name), encoding="utf-8")


class IsolatedConfig(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        env = patch.dict(os.environ, {"PONEGLYPH_CONFIG_DIR": temporary.name})
        env.start()
        self.addCleanup(env.stop)
        self.tmp = Path(temporary.name)


class WeakMcpHitTests(unittest.TestCase):
    def test_boundaries_and_zero_terms(self):
        # Zero terms is unnamed in the docstring; 0 * 4 <= 0, so that hit is weak.
        cases = [
            (0, 0, True), (1, 0, False), (0, 1, True), (1, 1, False),
            (0, 2, True), (1, 2, False), (2, 2, False),
            (0, 3, True), (1, 3, True), (2, 3, False), (3, 3, False),
            (1, 4, True), (2, 4, False), (4, 4, False),
            (1, 5, True), (2, 5, False), (2, 8, True), (3, 8, False),
        ]
        for matched, terms, weak in cases:
            with self.subTest(matched=matched, terms=terms):
                self.assertIs(_weak_mcp_hit(matched, terms), weak)


class DistinctlyGermanTests(IsolatedConfig):
    def setUp(self):
        super().setUp()
        self.words = _Words(
            german={"website", "design", "bad", "wand"},
            translations={
                "website": {"website", "webseite"}, "design": {"design", "gestaltung"},
                "bad": {"bathroom", "schlecht"}, "wand": {"wall"},
            },
        )

    def test_hand_made_and_glossary_cases(self):
        handmade = [
            ("website", False), ("design", False), ("bad", True), ("wand", True),
            ("Bad", True), ("WAND", True), ("bathroom", False), ("the", False),
        ]
        for token, expected in handmade:
            with self.subTest(source="handmade", token=token):
                self.assertIs(_distinctly_german(token, self.words), expected)
        words = lexicon()
        glossary = [("website", False), ("design", False), ("bad", True),
                    ("wand", True), ("bathroom", False)]
        for token, expected in glossary:
            with self.subTest(source="glossary", token=token):
                self.assertIs(_distinctly_german(token, words), expected)


class PreferMultilingualTests(IsolatedConfig):
    def test_positive_and_negative_cases(self):
        cases = [
            ([], [{"matched_terms": []}], False),
            (["bad"], [], False),
            (["website", "design"], [{"matched_terms": ["website"]}], False),
            (["bad", "gateway"], [{"matched_terms": ["bad", "gateway"]}], False),
            (["schimmel", "bad"], [{"matched_terms": ["bad"]}], True),
            (["bad"], [{}], True),
            (["schimmel", "bad"], [{"matched_terms": ["schimmel", "bad"]}], False),
        ]
        for terms, matches, expected in cases:
            with self.subTest(terms=terms, matches=matches):
                self.assertIs(_prefer_multilingual_for_german(terms, matches), expected)


class CsvTests(unittest.TestCase):
    def test_whitespace_empty_items_and_empty_string(self):
        cases = [("", []), ("a", ["a"]), (" a, b ", ["a", "b"]), ("a,,b", ["a", "b"]),
                 (" , , ", []), ("a, a, b", ["a", "b"]), ("a,b,a", ["a", "b"])]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(_csv(value), expected)


class OsReasonTests(unittest.TestCase):
    def test_windows_paths_errno_only_and_fallbacks(self):
        windows = r"C:\Skills\bad-io"
        error = PermissionError(errno.EACCES, "Permission denied", windows)
        reason = _os_reason(error)
        self.assertEqual(reason, f"[Errno {errno.EACCES}] Permission denied: {windows}")
        self.assertNotIn("\\\\", reason)
        self.assertEqual(_os_reason(OSError(errno.EIO, "Input/output error"), windows),
                         f"[Errno {errno.EIO}] Input/output error: {windows}")
        self.assertEqual(_os_reason(OSError(errno.EIO, "Input/output error")),
                         f"[Errno {errno.EIO}] Input/output error")
        # strerror is missing, so the helper falls back to str(error).
        self.assertEqual(_os_reason(OSError("custom text")), "custom text")
        self.assertEqual(_os_reason(OSError(errno.EIO)), str(OSError(errno.EIO)))
        winerror = OSError(errno.ELOOP, "Cannot resolve", windows)
        winerror.winerror = 1921
        self.assertEqual(_os_reason(winerror), f"[WinError 1921] Cannot resolve: {windows}")
        self.assertEqual(_os_reason(OSError(errno.ENOENT, "No such file or directory", "a b", None, "c")),
                         f"[Errno {errno.ENOENT}] No such file or directory: a b -> c")


class FingerprintTests(unittest.TestCase):
    def test_stable_order_independent_and_sensitive_to_content(self):
        first, second = {"b": b"2", "a": b"1"}, {"a": b"1", "b": b"2"}
        self.assertEqual(_fingerprint(first), _fingerprint(first))
        self.assertEqual(_fingerprint(first), _fingerprint(second))
        self.assertRegex(_fingerprint(first), r"\A[0-9a-f]{64}\Z")
        base = {"SKILL.md": b"hello"}
        self.assertNotEqual(_fingerprint(base), _fingerprint({"SKILL.md": b"hellp"}))
        self.assertNotEqual(_fingerprint(base), _fingerprint({"README.md": b"hello"}))
        self.assertNotEqual(_fingerprint(base), _fingerprint({}))


class ValidateArgumentsTests(unittest.TestCase):
    def test_valid_arguments_for_each_library_operation_pass(self):
        cases = [
            ("find", {"query": "csv export"}), ("find", {"query": "csv export", "limit": 8}),
            ("open", {"id": "tiny-skill"}),
            ("open", {"id": "tiny-skill", "fingerprint": "a" * 64, "resource": "notes.md"}),
            ("search", {"query": "csv"}),
            ("search", {"query": "csv", "context": "cli", "tags": ["data"], "limit": 20, "offset": 0}),
            ("list", {}), ("list", {"tags": ["data"], "limit": 20, "offset": 0}),
        ]
        for operation, arguments in cases:
            with self.subTest(operation=operation, arguments=arguments):
                self.assertIsNone(validate_arguments(operation, arguments))

    def test_operations_match_the_mcp_tool_schemas(self):
        schemas = {item["name"]: item["input_schema"] for item in tool_definitions()}
        self.assertEqual(set(OPERATIONS.values()), set(schemas))
        allowed = {
            "find": {"query", "limit"}, "open": {"id", "fingerprint", "resource"},
            "search": {"query", "context", "tags", "limit", "offset"},
            "list": {"tags", "limit", "offset"},
        }
        for operation, tool in OPERATIONS.items():
            with self.subTest(operation=operation):
                self.assertEqual(set(schemas[tool]["properties"]), allowed[operation])

    def test_unknown_operation_unknown_keys_and_nulls(self):
        cases = [
            ("skill_find", {"query": "x"}, ValueError, "unknown skill operation: skill_find"),
            ("delete", {}, ValueError, "unknown skill operation: delete"),
            ("list", {"query": "x"}, SkillError, "unknown skill tool argument"),
            ("open", {"tags": None}, SkillError, "unknown skill tool argument"),
            ("find", {}, SkillError, "query is required"),
            ("search", {"query": None}, SkillError, "query is required"),
            ("open", {"fingerprint": "f"}, SkillError, "id is required"),
            ("list", {"limit": None}, SkillError, "limit cannot be null; omit optional arguments instead"),
            ("open", {"id": "a", "resource": None}, SkillError,
             "resource cannot be null; omit optional arguments instead"),
        ]
        for operation, arguments, error_type, message in cases:
            with self.subTest(operation=operation, arguments=arguments):
                with self.assertRaises(error_type) as raised:
                    validate_arguments(operation, arguments)
                self.assertIs(type(raised.exception), error_type)
                self.assertEqual(str(raised.exception), message)

    def test_types_and_numeric_bounds_are_left_to_the_catalog(self):
        # validate_arguments only rejects unknown, missing and null arguments.
        passing = [
            ("list", {"limit": True}), ("list", {"limit": -1}), ("list", {"limit": 101}),
            ("list", {"offset": -1}), ("list", {"offset": MAX_OFFSET + 1}),
            ("find", {"query": "x", "limit": True}), ("search", {"query": 1}), ("open", {"id": 1}),
        ]
        for operation, arguments in passing:
            with self.subTest(operation=operation, arguments=arguments):
                self.assertIsNone(validate_arguments(operation, arguments))


class CatalogArgumentBoundsTests(IsolatedConfig):
    def setUp(self):
        super().setUp()
        root = self.tmp / "skills"
        write_minimal(root / "tiny-skill")
        self.catalog = load_skill_catalog([root])

    def test_find_and_browse_reject_bad_types_and_bounds(self):
        find_limit = "limit must be an integer from 1 to 20"
        browse_limit = "limit must be an integer from 1 to 100"
        offset = f"offset must be an integer from 0 to {MAX_OFFSET}"
        cases = [
            (lambda: self.catalog.find("tiny", limit=True), find_limit),
            (lambda: self.catalog.find("tiny", limit=0), find_limit),
            (lambda: self.catalog.find("tiny", limit=MAX_CHOICES + 1), find_limit),
            (lambda: self.catalog.find(None), "query must contain 1..1000 characters"),
            (lambda: self.catalog.browse(limit=True), browse_limit),
            (lambda: self.catalog.browse(limit=-1), browse_limit),
            (lambda: self.catalog.browse(limit=101), browse_limit),
            (lambda: self.catalog.browse(offset=True), offset),
            (lambda: self.catalog.browse(offset=-1), offset),
            (lambda: self.catalog.browse(offset=MAX_OFFSET + 1), offset),
            (lambda: self.catalog.browse(query=1), "query must contain 1..1000 characters"),
            (lambda: self.catalog.open(1), "id must be a valid skill name"),
        ]
        for call, message in cases:
            with self.subTest(message=message):
                with self.assertRaises(SkillError) as raised:
                    call()
                self.assertEqual(str(raised.exception), message)
        self.assertTrue(self.catalog.find("tiny")["skills"])
        self.assertEqual(self.catalog.browse()["skills"][0]["id"], "tiny-skill")
        self.assertEqual(self.catalog.open("tiny-skill")["id"], "tiny-skill")


class PackageHelperTests(unittest.TestCase):
    def test_minimal_skill_loads_and_a_plain_folder_is_still_a_directory_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill = root / "tiny-skill"
            write_minimal(skill)
            loaded = load_package(skill)
            self.assertEqual((loaded.id, set(loaded.files)), ("tiny-skill", {"SKILL.md"}))
            self.assertEqual(loaded.fingerprint, _fingerprint(loaded.files))
            self.assertTrue(_is_package_candidate(skill))
            empty = root / "empty-folder"
            empty.mkdir()
            # A folder without SKILL.md is still a directory, so it is a candidate.
            # Scanning later skips it when SKILL.md is missing; load_package refuses it.
            self.assertTrue(_is_package_candidate(empty))
            with self.assertRaises(SkillError) as raised:
                load_package(empty)
            self.assertEqual(str(raised.exception), "missing or non-UTF-8 SKILL.md")
            plain = root / "notes.txt"
            plain.write_text("not a package", encoding="utf-8")
            self.assertFalse(_is_package_candidate(plain))
            self.assertFalse(_is_package_candidate(root / "missing"))


if __name__ == "__main__":
    unittest.main()
