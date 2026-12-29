"""Direct tests for GitHub Actions workflow command escaping and annotations."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from poneglyph.github_actions import (  # noqa: E402
    escape_github_data,
    escape_github_property,
    format_github_annotation,
)


class EscapeGithubPropertyTests(unittest.TestCase):
    def test_escapes_percent_cr_lf_colon_and_comma(self) -> None:
        self.assertEqual(
            escape_github_property("100%\r\nfile:a,b"),
            "100%25%0D%0Afile%3Aa%2Cb",
        )

    def test_percent_is_escaped_first_so_sequences_are_not_doubled(self) -> None:
        self.assertEqual(escape_github_property("%0A"), "%250A")
        self.assertEqual(escape_github_property("%0D"), "%250D")
        self.assertEqual(escape_github_property("%3A"), "%253A")
        self.assertEqual(escape_github_property("%2C"), "%252C")
        self.assertEqual(escape_github_property("%25"), "%2525")
        self.assertEqual(escape_github_property("%%"), "%25%25")


class EscapeGithubDataTests(unittest.TestCase):
    def test_escapes_percent_cr_and_lf(self) -> None:
        self.assertEqual(escape_github_data("100%\r\nnext"), "100%25%0D%0Anext")

    def test_colon_and_comma_are_left_unchanged(self) -> None:
        self.assertEqual(escape_github_data("a:b,c"), "a:b,c")
        self.assertEqual(escape_github_data("%0A:,"), "%250A:,")


class FormatGithubAnnotationTests(unittest.TestCase):
    def test_no_properties_uses_plain_command(self) -> None:
        self.assertEqual(format_github_annotation("error", "msg"), "::error::msg")
        self.assertEqual(format_github_annotation("warning", "hello"), "::warning::hello")

    def test_file_line_and_title_keep_that_order(self) -> None:
        self.assertEqual(
            format_github_annotation("warning", "broken", title="T", file="F", line=12),
            "::warning file=F,line=12,title=T::broken",
        )
        self.assertEqual(
            format_github_annotation("notice", "m", title="T", file="F"),
            "::notice file=F,title=T::m",
        )
        self.assertEqual(
            format_github_annotation("error", "m", line=4),
            "::error line=4::m",
        )
        self.assertEqual(
            format_github_annotation("error", "m", title="T"),
            "::error title=T::m",
        )

    def test_line_is_omitted_when_zero_negative_none_or_non_int(self) -> None:
        for line in (0, -1, -12, None, 1.5, "3"):
            with self.subTest(line=line):
                self.assertEqual(
                    format_github_annotation("error", "m", file="F", line=line),  # type: ignore[arg-type]
                    "::error file=F::m",
                )

    def test_bool_line_follows_int_subclass_behavior(self) -> None:
        # bool is a subclass of int, so True is treated as a positive line number
        # and False is treated as zero and omitted.
        self.assertEqual(
            format_github_annotation("error", "m", file="F", line=True),
            "::error file=F,line=True::m",
        )
        self.assertEqual(
            format_github_annotation("error", "m", file="F", line=False),
            "::error file=F::m",
        )

    def test_empty_file_and_title_are_omitted(self) -> None:
        self.assertEqual(
            format_github_annotation("error", "m", file="", title=""),
            "::error::m",
        )
        self.assertEqual(
            format_github_annotation("error", "m", file="", title="", line=3),
            "::error line=3::m",
        )
        self.assertEqual(
            format_github_annotation("error", "m", file="F", title=""),
            "::error file=F::m",
        )
        self.assertEqual(
            format_github_annotation("error", "m", file="", title="T"),
            "::error title=T::m",
        )

    def test_properties_and_message_use_their_own_escaping(self) -> None:
        self.assertEqual(
            format_github_annotation(
                "error",
                "a:b,c%d\n",
                title="t:x,y",
                file="p:q,r",
                line=2,
            ),
            "::error file=p%3Aq%2Cr,line=2,title=t%3Ax%2Cy::a:b,c%25d%0A",
        )


if __name__ == "__main__":
    unittest.main()
