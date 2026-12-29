"""Direct tests for strict JSON decoding at protocol and config boundaries."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from poneglyph.jsonutil import (  # noqa: E402
    MAX_JSON_NESTING_DEPTH,
    DuplicateJsonKeyError,
    strict_json_loads,
)


def nest_arrays(depth: int) -> str:
    return "[" * depth + "0" + "]" * depth


def nest_objects(depth: int) -> str:
    text = "0"
    for _ in range(depth):
        text = '{"k":' + text + "}"
    return text


def nest_mixed(depth: int) -> str:
    text = "0"
    for index in range(depth):
        if index % 2 == 0:
            text = "[" + text + "]"
        else:
            text = '{"k":' + text + "}"
    return text


class StrictJsonLoadsTests(unittest.TestCase):
    def test_valid_values_match_json_loads(self) -> None:
        samples = [
            '{"a": 1, "b": [true, false, null]}',
            "[1, 2, 3]",
            '"hello"',
            "42",
            "-7",
            "3.5",
            "true",
            "false",
            "null",
            "{}",
            "[]",
            '  {"x": "y"}  ',
            '{"nested": {"list": [1, {"ok": true}]}}',
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertEqual(strict_json_loads(sample), json.loads(sample))

    def test_duplicate_object_names_raise(self) -> None:
        cases = [
            '{"a": 1, "a": 2}',
            '{"outer": {"k": 1, "k": 2}}',
            '[{"x": 1, "x": 2}]',
            '{"a": {"b": 1}, "a": {"b": 2}}',
        ]
        for sample in cases:
            with self.subTest(sample=sample):
                with self.assertRaises(DuplicateJsonKeyError) as raised:
                    strict_json_loads(sample)
                self.assertIsInstance(raised.exception, ValueError)
                self.assertIn("duplicate JSON object name", str(raised.exception))

    def test_duplicate_json_key_error_is_value_error(self) -> None:
        self.assertTrue(issubclass(DuplicateJsonKeyError, ValueError))
        with self.assertRaises(ValueError):
            strict_json_loads('{"same": 1, "same": 2}')

    def test_nonstandard_numbers_are_rejected(self) -> None:
        cases = [
            "NaN",
            "Infinity",
            "-Infinity",
            '{"n": NaN}',
            "[Infinity]",
            "[-Infinity]",
            '{"n": Infinity}',
        ]
        for sample in cases:
            with self.subTest(sample=sample):
                with self.assertRaises(ValueError) as raised:
                    strict_json_loads(sample)
                self.assertIn("non-standard JSON number is not allowed", str(raised.exception))

    def test_nesting_at_the_limit_is_accepted(self) -> None:
        for name, builder in (
            ("arrays", nest_arrays),
            ("objects", nest_objects),
            ("mixed", nest_mixed),
        ):
            with self.subTest(kind=name):
                payload = builder(MAX_JSON_NESTING_DEPTH)
                self.assertEqual(strict_json_loads(payload), json.loads(payload))

    def test_nesting_one_level_past_the_limit_is_rejected(self) -> None:
        for name, builder in (
            ("arrays", nest_arrays),
            ("objects", nest_objects),
            ("mixed", nest_mixed),
        ):
            with self.subTest(kind=name):
                payload = builder(MAX_JSON_NESTING_DEPTH + 1)
                with self.assertRaises(ValueError) as raised:
                    strict_json_loads(payload)
                self.assertIn("nesting exceeds the maximum depth", str(raised.exception))
                self.assertIn(str(MAX_JSON_NESTING_DEPTH), str(raised.exception))

    def test_brackets_inside_strings_do_not_count_toward_depth(self) -> None:
        noisy = "[" * (MAX_JSON_NESTING_DEPTH + 8) + "{" * (MAX_JSON_NESTING_DEPTH + 8)
        payload = json.dumps({"text": noisy, "ok": True})
        self.assertEqual(strict_json_loads(payload), {"text": noisy, "ok": True})

        escaped_quote = '{"note": "say \\"[[[{{{", "nested": [1, {"ok": true}]}'
        self.assertEqual(
            strict_json_loads(escaped_quote),
            {"note": 'say "[[[{{{', "nested": [1, {"ok": True}]},
        )

        # A string whose decoded value ends with a backslash is written with \\\\
        # before the closing quote; the following nesting must still be counted.
        trailing_backslash = '{"note": "foo\\\\", "nested": {"items": [1, {"ok": true}]}}'
        self.assertEqual(
            strict_json_loads(trailing_backslash),
            {"note": "foo\\", "nested": {"items": [1, {"ok": True}]}},
        )

        deep_after_backslash = (
            '{"note": "end\\\\", "nested": ' + nest_arrays(MAX_JSON_NESTING_DEPTH - 1) + "}"
        )
        decoded = strict_json_loads(deep_after_backslash)
        self.assertEqual(decoded["note"], "end\\")
        self.assertEqual(decoded["nested"], json.loads(nest_arrays(MAX_JSON_NESTING_DEPTH - 1)))

    def test_bytes_and_bytearray_utf8_and_utf16(self) -> None:
        text = '{"a": 1, "b": [2, true]}'
        expected = json.loads(text)
        utf8 = text.encode("utf-8")
        utf8_bom = b"\xef\xbb\xbf" + utf8
        utf16_le = b"\xff\xfe" + text.encode("utf-16-le")
        utf16_be = b"\xfe\xff" + text.encode("utf-16-be")
        for label, raw in (
            ("utf-8 bytes", utf8),
            ("utf-8 bytearray", bytearray(utf8)),
            ("utf-8 bom bytes", utf8_bom),
            ("utf-8 bom bytearray", bytearray(utf8_bom)),
            ("utf-16-le bytes", utf16_le),
            ("utf-16-le bytearray", bytearray(utf16_le)),
            ("utf-16-be bytes", utf16_be),
            ("utf-16-be bytearray", bytearray(utf16_be)),
        ):
            with self.subTest(label=label):
                self.assertEqual(strict_json_loads(raw), expected)

    def test_non_text_input_raises_type_error_with_class_name(self) -> None:
        for value in (1, None, 3.5, True, {"a": 1}, ["x"]):
            with self.subTest(value=value):
                with self.assertRaises(TypeError) as raised:
                    strict_json_loads(value)  # type: ignore[arg-type]
                self.assertIn(value.__class__.__name__, str(raised.exception))

    def test_deep_nesting_raises_value_error_never_recursion_error(self) -> None:
        payloads = [
            nest_arrays(2000),
            nest_objects(2000),
            nest_mixed(2000),
            nest_arrays(MAX_JSON_NESTING_DEPTH + 1),
        ]
        for payload in payloads:
            with self.subTest(prefix=payload[:24], length=len(payload)):
                try:
                    strict_json_loads(payload)
                except RecursionError:
                    self.fail("strict_json_loads raised RecursionError")
                except ValueError as error:
                    self.assertIn("nesting exceeds", str(error))
                else:
                    self.fail("strict_json_loads accepted nesting beyond the limit")


if __name__ == "__main__":
    unittest.main()
