"""Direct tests for terminal escaping and TTY detection helpers."""

from __future__ import annotations

import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.terminal import (  # noqa: E402
    escape_json_text,
    escape_terminal,
    is_terminal,
)


class EscapeTerminalTests(unittest.TestCase):
    def test_plain_and_non_ascii_letters_are_unchanged(self) -> None:
        cases = {
            "empty": "",
            "ascii": "Hello, world!",
            "latin": "café naïve",
            "cjk": "中文日本語",
            "mixed": "Skill: résumé / 設計",
        }
        for label, text in cases.items():
            with self.subTest(case=label):
                self.assertEqual(escape_terminal(text), text)
                self.assertEqual(escape_terminal(text, keep_layout=True), text)

    def test_controls_and_format_characters_are_escaped(self) -> None:
        cases = {
            "esc": ("\x1b", "\\x1b"),
            "ansi csi": ("\x1b[31mred\x1b[0m", "\\x1b[31mred\\x1b[0m"),
            "nul": ("\x00", "\\x00"),
            "del": ("\x7f", "\\x7f"),
            "c1 csi": ("\x9b", "\\x9b"),
            "c1 nel": ("\x85", "\\x85"),
            "bidi override": ("\u202e", "\\u202e"),
            "bidi isolate": ("\u2066", "\\u2066"),
            "zero-width space": ("\u200b", "\\u200b"),
            "zwnj": ("\u200c", "\\u200c"),
            "bom": ("\ufeff", "\\ufeff"),
            # U+00AD is Cf, but its code point is <= 0xFF so the helper uses \xNN.
            "soft hyphen": ("\u00ad", "\\xad"),
            "tag character": ("\U000e0001", "\\U000e0001"),
            "line separator": ("\u2028", "\\u2028"),
            "paragraph separator": ("\u2029", "\\u2029"),
            "lone surrogate": ("\udcff", "\\udcff"),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(case=label):
                self.assertEqual(escape_terminal(text), expected)
                self.assertEqual(escape_terminal(f"a{text}b"), f"a{expected}b")

    def test_undecodable_bytes_from_fsdecode_are_escaped(self) -> None:
        # What os.fsdecode gives on POSIX. On Windows it uses surrogatepass and raises for this byte.
        decoded = b"name\xff".decode("utf-8", "surrogateescape")
        escaped = escape_terminal(decoded)
        self.assertNotIn("\udcff", escaped)
        self.assertEqual(escaped, "name\\udcff")
        escaped.encode("utf-8")

    def test_zwj_and_variation_selector_are_kept(self) -> None:
        cases = {
            "zwj": "\u200d",
            "emoji sequence": "\U0001f468\u200d\U0001f4bb",
            "variation selector": "\ufe0f",
            "heart with vs16": "\u2764\ufe0f",
            "rainbow flag": "\U0001f3f3\ufe0f\u200d\U0001f308",
        }
        for label, text in cases.items():
            with self.subTest(case=label):
                self.assertEqual(escape_terminal(text), text)
                self.assertEqual(escape_terminal(text, keep_layout=True), text)

    def test_backslashes_are_left_untouched(self) -> None:
        cases = {
            "windows path": r"C:\Users\name\skill",
            "literal escape text": r"looks like \x1b",
            "trailing slash": "folder\\",
        }
        for label, text in cases.items():
            with self.subTest(case=label):
                self.assertEqual(escape_terminal(text), text)

    def test_keep_layout_false_escapes_lf_tab_and_cr(self) -> None:
        cases = {
            "lf": ("a\nb", "a\\x0ab"),
            "tab": ("a\tb", "a\\x09b"),
            "cr": ("a\rb", "a\\x0db"),
            "crlf": ("a\r\nb", "a\\x0d\\x0ab"),
            "trailing cr": ("a\r", "a\\x0d"),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(case=label):
                self.assertEqual(escape_terminal(text), expected)
                self.assertEqual(escape_terminal(text, keep_layout=False), expected)

    def test_keep_layout_true_keeps_lf_tab_and_crlf_unit(self) -> None:
        cases = {
            "lf": ("a\nb", "a\nb"),
            "tab": ("a\tb", "a\tb"),
            "crlf unit": ("a\r\nb", "a\r\nb"),
            "mixed layout": ("a\r\nb\n\tc", "a\r\nb\n\tc"),
            "lone cr": ("a\rb", "a\\x0db"),
            "trailing cr": ("a\r", "a\\x0d"),
            "cr then tab": ("a\r\tb", "a\\x0d\tb"),
            "controls still escaped": ("a\n\x1b[0m\u2028", "a\n\\x1b[0m\\u2028"),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(case=label):
                self.assertEqual(escape_terminal(text, keep_layout=True), expected)


class EscapeJsonTextTests(unittest.TestCase):
    def test_round_trip_keeps_original_value(self) -> None:
        values = {
            "ordinary": "hello",
            "del": "a\x7fb",
            "c1": "a\x9bb",
            "bidi": "a\u202eb",
            "line separator": "a\u2028b",
            "paragraph separator": "a\u2029b",
            "lone surrogate": "a\udcffb",
            "astral cf": "a\U000e0001b",
            "zwj emoji": "\U0001f468\u200d\U0001f4bb",
            "object": {"k\u202e": ["\x7f", "\x85", "\u2028", "\U000e0001"]},
            "list": ["\udcff", "ok", "\u200b"],
        }
        for label, value in values.items():
            with self.subTest(case=label):
                raw = json.dumps(value, ensure_ascii=False)
                escaped = escape_json_text(raw)
                self.assertEqual(json.loads(escaped), value)
                escaped.encode("utf-8")

    def test_astral_cf_becomes_surrogate_pair_escape(self) -> None:
        raw = json.dumps("\U000e0001", ensure_ascii=False)
        escaped = escape_json_text(raw)
        self.assertEqual(escaped, '"\\udb40\\udc01"')
        self.assertEqual(json.loads(escaped), "\U000e0001")

    def test_structural_newlines_from_indent_are_kept(self) -> None:
        payload = {"k": "x\u202e", "n": 1}
        raw = json.dumps(payload, indent=2, ensure_ascii=False)
        escaped = escape_json_text(raw)
        self.assertIn("\n", escaped)
        self.assertEqual(escaped.count("\n"), raw.count("\n"))
        self.assertEqual(json.loads(escaped), payload)
        self.assertIn("\\u202e", escaped)

    def test_zwj_and_ordinary_text_are_unchanged(self) -> None:
        cases = {
            "ordinary": json.dumps("plain text", ensure_ascii=False),
            "zwj": json.dumps("\U0001f468\u200d\U0001f4bb", ensure_ascii=False),
            "non-ascii": json.dumps("café", ensure_ascii=False),
        }
        for label, raw in cases.items():
            with self.subTest(case=label):
                self.assertEqual(escape_json_text(raw), raw)


class IsTerminalTests(unittest.TestCase):
    def test_object_without_isatty_is_false(self) -> None:
        self.assertFalse(is_terminal(object()))
        self.assertFalse(is_terminal(None))

    def test_isatty_return_value_is_used(self) -> None:
        class Stream:
            def __init__(self, value: bool) -> None:
                self._value = value

            def isatty(self) -> bool:
                return self._value

        cases = {"true": (True, True), "false": (False, False)}
        for label, (returned, expected) in cases.items():
            with self.subTest(case=label):
                self.assertIs(is_terminal(Stream(returned)), expected)

    def test_isatty_errors_are_false(self) -> None:
        class Closed:
            def isatty(self) -> bool:
                raise ValueError("I/O operation on closed file")

        class Broken:
            def isatty(self) -> bool:
                raise OSError("not a terminal")

        cases = {"value error": Closed(), "os error": Broken()}
        for label, stream in cases.items():
            with self.subTest(case=label):
                self.assertFalse(is_terminal(stream))

    def test_string_io_is_false(self) -> None:
        self.assertFalse(is_terminal(io.StringIO()))
        self.assertFalse(is_terminal(io.StringIO("already written")))


if __name__ == "__main__":
    unittest.main()
