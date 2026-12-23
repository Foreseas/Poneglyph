"""Tolerant and strict frontmatter parsing."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.frontmatter import (  # noqa: E402
    FormatError, first_heading, first_paragraph, parse_lenient, parse_strict, split_frontmatter, suggest_sections
)

STRICT_OK = """---
name: my-skill
description: "Does things."
metadata:
  version: "1.2.3"
  tags: "a, b"
---

# Body
"""


class LenientTests(unittest.TestCase):
    def test_folded_and_literal_blocks(self):
        meta, body = parse_lenient("---\nname: x\ndescription: >-\n  one\n  two\n\n  three\nnotes: |\n  a\n   b\n---\nBody\n")
        self.assertEqual(meta["description"], "one two\nthree")
        self.assertEqual(meta["notes"], "a\n b")
        self.assertEqual(body.strip(), "Body")

    def test_lists_nested_mappings_and_flow_lists(self):
        meta, _ = parse_lenient("---\ntags:\n  - a\n  - 'b c'\ncategory: [x, \"y, z\"]\nmetadata:\n    version: 2\n    deep:\n      k: v\n---\n")
        self.assertEqual(meta["tags"], ["a", "b c"])
        self.assertEqual(meta["category"], ["x", "y, z"])
        self.assertEqual(meta["metadata"]["version"], "2")
        self.assertEqual(meta["metadata"]["deep"], {"k": "v"})

    def test_quotes_comments_bom_and_crlf(self):
        text = "\ufeff---\r\nname: \"q: uoted\"\r\nlabel: plain # comment\r\nempty:\r\n---\r\nBody\r\n"
        meta, body = parse_lenient(text)
        self.assertEqual(meta["name"], "q: uoted")
        self.assertEqual(meta["label"], "plain")
        self.assertEqual(meta["empty"], "")
        self.assertEqual(body.strip(), "Body")

    def test_no_or_unclosed_frontmatter_is_all_body(self):
        self.assertEqual(parse_lenient("# Title\n\ntext")[0], {})
        meta, body = parse_lenient("---\nname: x\nno end")
        self.assertEqual(meta, {})
        self.assertIn("no end", body)
        self.assertEqual(split_frontmatter("")[0], None)

    def test_garbage_lines_are_skipped_not_fatal(self):
        meta, _ = parse_lenient("---\n: nokey\njust text\n   - stray\nkey:value\nok: 1\n---\n")
        self.assertEqual(meta, {"ok": "1"})

    def test_heading_and_paragraph(self):
        body = "```\n# not a heading\n```\n# Real\n\n| table |\n\nFirst para\ncontinues.\n\nSecond."
        self.assertEqual(first_heading(body), "Real")
        self.assertEqual(first_paragraph(body), "First para continues.")
        self.assertTrue(first_paragraph("word " * 200, limit=50).endswith("\u2026"))


class StrictTests(unittest.TestCase):
    def test_valid(self):
        fields, metadata, body = parse_strict(STRICT_OK)
        self.assertEqual((fields["name"], metadata["version"], metadata["tags"]), ("my-skill", "1.2.3", "a, b"))
        self.assertEqual(body, "# Body")

    def test_rejections(self):
        cases = {
            "no frontmatter": ("# x", "must start with ---"),
            "unclosed": ("---\nname: a\n", "not closed"),
            "underscore key": (STRICT_OK.replace("  tags:", "  my_tags:"), "expected a scalar frontmatter field"),
            "four-space metadata": (STRICT_OK.replace("  tags:", "    tags:"), "exactly two spaces"),
            "unknown field": (STRICT_OK.replace("name: my-skill", "name: my-skill\nowner: x"), "unsupported frontmatter field: owner"),
            "colon in plain": (STRICT_OK.replace('"Does things."', "Does: things"), "quoted, single-line"),
            "hash in plain": (STRICT_OK.replace('"Does things."', "Does #things"), "quoted, single-line"),
            "bad version": (STRICT_OK.replace("1.2.3", "1.2"), "major.minor.patch"),
            "bad name": (STRICT_OK.replace("my-skill", "My Skill"), "lowercase hyphenated slug"),
            "empty body": (STRICT_OK.replace("# Body", ""), "must contain instructions"),
            "duplicate": (STRICT_OK.replace('description: "Does things."', 'description: "a"\ndescription: "b"'), "duplicate frontmatter field"),
            "block scalar": (STRICT_OK.replace('"Does things."', ">-"), "quoted, single-line"),
        }
        for label, (text, message) in cases.items():
            with self.subTest(case=label):
                with self.assertRaisesRegex(FormatError, message):
                    parse_strict(text)



class SuggestSectionsTests(unittest.TestCase):
    def test_fuzzy_and_substring_suggestions(self):
        headings = ["Main Title", "Setup Guide", "Details", "Troubleshooting", "Configuration Reference"]
        # Close typo via difflib
        self.assertEqual(suggest_sections("Setp Guide", headings), ["Setup Guide"])
        self.assertEqual(suggest_sections("Troubleshotting", headings), ["Troubleshooting"])
        # Case-insensitive substring fallback when difflib cutoff alone would miss
        self.assertEqual(suggest_sections("ref", headings), ["Configuration Reference"])
        # Reverse substring fallback (query longer than heading)
        self.assertEqual(suggest_sections("Setup Guide Extra Notes", headings), ["Setup Guide"])
        # Works with heading dicts too and preserves original casing
        heading_dicts = [{"level": 2, "title": h, "line": i + 1} for i, h in enumerate(headings)]
        self.assertEqual(suggest_sections("detials", heading_dicts), ["Details"])
        # Respects limit and deduplicates case-insensitively
        dup_headings = ["Setup Guide", "setup guide", "Setup Steps", "Setup Notes", "Setup FAQ"]
        self.assertEqual(len(suggest_sections("Setup", dup_headings, limit=2)), 2)
        self.assertEqual(suggest_sections("Setup", dup_headings, limit=0), [])
        self.assertEqual(suggest_sections("   ", headings), [])
        # Unrelated query returns empty list
        self.assertEqual(suggest_sections("zzzzzz", headings), [])


if __name__ == "__main__":
    unittest.main()
