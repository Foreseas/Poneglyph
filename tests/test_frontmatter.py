"""Tolerant and strict frontmatter parsing."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.frontmatter import (  # noqa: E402
    FormatError,
    body_start,
    extract_headings,
    extract_section,
    first_heading,
    first_paragraph,
    parse_lenient,
    parse_strict,
    split_frontmatter,
    suggest_sections,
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


def _strict_skill(
    *,
    name: str = "my-skill",
    description: str = '"Does things."',
    version: str = '"1.2.3"',
    extra_top: str = "",
    extra_meta: str = "",
    body: str = "# Body",
    open_line: str = "---",
    close_line: str = "---",
) -> str:
    parts = [open_line, f"name: {name}", f"description: {description}"]
    if extra_top:
        parts.append(extra_top.rstrip("\n"))
    parts.append("metadata:")
    parts.append(f"  version: {version}")
    if extra_meta:
        parts.append(extra_meta.rstrip("\n"))
    parts.extend([close_line, "", body, ""])
    return "\n".join(parts)


class SplitFrontmatterTests(unittest.TestCase):
    def test_split_edge_cases(self):
        cases = {
            "bom": (
                "\ufeff---\nname: x\n---\nBody",
                (["name: x"], "Body"),
            ),
            "crlf": (
                "---\r\nname: x\r\n---\r\nBody\r\n",
                (["name: x"], "Body"),
            ),
            "leading blank lines": (
                "\n---\nname: x\n---\nBody",
                (None, "\n---\nname: x\n---\nBody"),
            ),
            "opening dashes with trailing spaces": (
                "---  \nname: x\n---\nBody",
                (["name: x"], "Body"),
            ),
            "closing dashes with trailing spaces": (
                "---\nname: x\n---  \nBody",
                (["name: x"], "Body"),
            ),
            "unclosed block": (
                "---\nname: x\nBody",
                (None, "---\nname: x\nBody"),
            ),
            "empty block": (
                "---\n---\nBody",
                ([], "Body"),
            ),
            "body starting right after the closing line": (
                "---\nname: x\n---\nBody starts",
                (["name: x"], "Body starts"),
            ),
            "dots close the block": (
                "---\nname: x\n...\nBody",
                (["name: x"], "Body"),
            ),
            "no frontmatter": (
                "# Title\n",
                (None, "# Title\n"),
            ),
            "empty text": (
                "",
                (None, ""),
            ),
            "bom without frontmatter": (
                "\ufeff# Title",
                (None, "# Title"),
            ),
            "blank line after close stays in the body": (
                "---\nname: x\n---\n\nBody",
                (["name: x"], "\nBody"),
            ),
            "closing line with no following body": (
                "---\nname: x\n---",
                (["name: x"], ""),
            ),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(case=label):
                self.assertEqual(split_frontmatter(text), expected)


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

    def test_block_scalar_styles_indentation_and_trailing_newlines(self):
        cases = {
            "folded > joins lines and keeps paragraph breaks": (
                "---\ndescription: >\n  one\n  two\n\n  three\n---\n",
                "description",
                "one two\nthree",
            ),
            "folded >- same as > after trailing blanks are dropped": (
                "---\ndescription: >-\n  one\n  two\n---\n",
                "description",
                "one two",
            ),
            "literal | keeps relative indent": (
                "---\nnotes: |\n  a\n   b\n---\n",
                "notes",
                "a\n b",
            ),
            "literal |- same as | after trailing blanks are dropped": (
                "---\nnotes: |-\n  a\n  b\n---\n",
                "notes",
                "a\nb",
            ),
            "literal | keeps an internal blank line": (
                "---\nnotes: |\n  a\n\n  b\n---\n",
                "notes",
                "a\n\nb",
            ),
            "folded > turns an internal blank into a paragraph break": (
                "---\nnotes: >\n  a\n\n  b\n---\n",
                "notes",
                "a\nb",
            ),
            "block indent is taken from the first content line": (
                "---\nnotes: |\n    a\n     b\n---\n",
                "notes",
                "a\n b",
            ),
            "literal | keeps extra indent beyond the block indent": (
                "---\nnotes: |\n  a\n    b\n  c\n---\n",
                "notes",
                "a\n  b\nc",
            ),
            "empty block scalar is an empty string": (
                "---\nnotes: |\n---\n",
                "notes",
                "",
            ),
            "block scalar ends at the next sibling key": (
                "---\ndescription: >\n  one\n  two\nname: x\n---\n",
                "description",
                "one two",
            ),
            "|+ currently strips trailing blank lines": (
                "---\nnotes: |+\n  a\n\n---\n",
                "notes",
                "a",
            ),
            "hash lines inside a literal block are content": (
                "---\nnotes: |\n  a\n  # not comment?\n---\n",
                "notes",
                "a\n# not comment?",
            ),
        }
        for label, (text, key, expected) in cases.items():
            with self.subTest(case=label):
                meta, _ = parse_lenient(text)
                self.assertEqual(meta[key], expected)
        meta, _ = parse_lenient("---\ndescription: >\n  one\n  two\nname: x\n---\n")
        self.assertEqual(meta["name"], "x")

    def test_nested_mappings_lists_flow_and_comments(self):
        cases = {
            "two-space nested mapping": (
                "---\nmetadata:\n  version: 2\n  extra: x\n---\n",
                {"metadata": {"version": "2", "extra": "x"}},
            ),
            "four-space nested mapping": (
                "---\nmetadata:\n    version: 2\n    extra: x\n---\n",
                {"metadata": {"version": "2", "extra": "x"}},
            ),
            "tab nested mapping": (
                "---\nmetadata:\n\tversion: 1\n---\n",
                {"metadata": {"version": "1"}},
            ),
            "indented top-level keys": (
                "---\n  name: x\n  description: y\n---\n",
                {"name": "x", "description": "y"},
            ),
            "mixed nested sibling indent keeps the first indent": (
                "---\nmetadata:\n    version: 2\n  extra: x\n---\n",
                {"metadata": {"version": "2"}},
            ),
            "dash lists": (
                "---\ntags:\n  - a\n  - 'b c'\n---\n",
                {"tags": ["a", "b c"]},
            ),
            "dash lists at column zero": (
                "---\ntags:\n- a\n- b\n---\n",
                {"tags": ["a", "b"]},
            ),
            "quoted comma inside a list item": (
                '---\ntags:\n  - "a, b"\n---\n',
                {"tags": ["a, b"]},
            ),
            "flow list with quoted commas": (
                '---\ncategory: [x, "y, z", \'a, b\']\n---\n',
                {"category": ["x", "y, z", "a, b"]},
            ),
            "empty flow list": (
                "---\ncategory: []\n---\n",
                {"category": []},
            ),
            "full-line and trailing comments": (
                "---\n# comment\nname: x # trailing\n---\n",
                {"name": "x"},
            ),
            "duplicate keys keep the first value": (
                "---\nname: a\nname: b\n---\n",
                {"name": "a"},
            ),
            "quoted keys": (
                '---\n"name": x\n---\n',
                {"name": "x"},
            ),
            "single-quoted escape": (
                "---\nname: 'it''s'\n---\n",
                {"name": "it's"},
            ),
            "nested list under a mapping": (
                "---\nmetadata:\n  tags:\n    - a\n    - b\n---\n",
                {"metadata": {"tags": ["a", "b"]}},
            ),
            "empty nested mapping is an empty string": (
                "---\nmetadata:\n---\n",
                {"metadata": ""},
            ),
            "dots close the header": (
                "---\nname: x\n...\nBody",
                {"name": "x"},
            ),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(case=label):
                meta, _ = parse_lenient(text)
                self.assertEqual(meta, expected)

    def test_plain_scalars_keep_string_types(self):
        text = "---\nn: 42\nf: 3.14\nb: true\nB: True\nz: false\nnullish: null\n---\n"
        meta, _ = parse_lenient(text)
        expected = {
            "n": "42",
            "f": "3.14",
            "b": "true",
            "B": "True",
            "z": "false",
            "nullish": "null",
        }
        self.assertEqual(meta, expected)
        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertIsInstance(meta[key], str)
                self.assertEqual(meta[key], value)

    def test_never_raises_on_unreadable_content(self):
        samples = {
            "empty": "",
            "no frontmatter": "# Title\n\ntext",
            "unclosed": "---\nname: x\nno end",
            "nul and brackets": "---\n\x00\n[[[\n---\n",
            "unclosed flow": "---\nkey: [\n---\n",
            "colon only": "---\n:\n---\n",
            "stray list": "---\n- item\n---\n",
            "missing space after colon": "---\nname:x\n---\n",
            "unterminated double quote": '---\nname: "unterminated\n---\n',
            "comment after quoted value stays in the fallback string": '---\nname: "x" # c\n---\n',
            "deep nesting": "---\n" + "\n".join("  " * i + f"k{i}:" for i in range(40)) + "\n---\n",
        }
        for label, text in samples.items():
            with self.subTest(case=label):
                meta, body = parse_lenient(text)
                self.assertIsInstance(meta, dict)
                self.assertIsInstance(body, str)
        meta, _ = parse_lenient('---\nname: "x" # c\n---\n')
        self.assertEqual(meta["name"], 'x" # c')
        meta, body = parse_lenient("---\nname: x\nno end")
        self.assertEqual(meta, {})
        self.assertIn("no end", body)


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

    def test_documented_rejection_rules(self):
        long_name = "a" * 65
        long_description = '"' + ("d" * 1025) + '"'
        cases = {
            "bom": ("\ufeff" + STRICT_OK, "must start with ---"),
            "leading blank line": ("\n" + STRICT_OK, "must start with ---"),
            "opening dashes with trailing spaces": (STRICT_OK.replace("---\n", "---  \n", 1), "must start with ---"),
            "closing dashes with trailing spaces": (STRICT_OK.replace("\n---\n", "\n---  \n", 1), "not closed"),
            "dots closer": (STRICT_OK.replace("\n---\n", "\n...\n", 1), "not closed"),
            "empty file": ("", "must start with ---"),
            "uppercase key": (STRICT_OK.replace("name:", "Name:"), "expected a scalar frontmatter field"),
            "digit-start key": (_strict_skill(extra_top="1bad: x"), "expected a scalar frontmatter field"),
            "hyphen-start key": (_strict_skill(extra_top="-bad: x"), "expected a scalar frontmatter field"),
            "unknown top-level key": (_strict_skill(extra_top="owner: x"), "unsupported frontmatter field: owner"),
            "metadata with a same-line value": (STRICT_OK.replace("metadata:\n", "metadata: oops\n"), "unsupported frontmatter field: metadata"),
            "one-space metadata indent": (STRICT_OK.replace("  tags:", " tags:"), "exactly two spaces"),
            "three-space metadata indent": (STRICT_OK.replace("  tags:", "   tags:"), "exactly two spaces"),
            "tab metadata indent": (STRICT_OK.replace("  tags:", "\ttags:"), "exactly two spaces"),
            "space before colon": (STRICT_OK.replace("name: my-skill", "name : my-skill"), "exactly two spaces"),
            "multi-line double-quoted value": (STRICT_OK.replace('"Does things."', '"Does\nthings."'), "invalid double-quoted scalar"),
            "unterminated single-quoted value": (STRICT_OK.replace('"Does things."', "'Does things."), "invalid single-quoted scalar"),
            "unquoted colon-space": (STRICT_OK.replace('"Does things."', "Does: things"), "quoted, single-line"),
            "unquoted hash comment": (STRICT_OK.replace('"Does things."', "Does #things"), "quoted, single-line"),
            "flow list value": (STRICT_OK.replace('"Does things."', "[a, b]"), "quoted, single-line"),
            "anchor value": (STRICT_OK.replace('"Does things."', "&x"), "quoted, single-line"),
            "literal block indicator": (STRICT_OK.replace('"Does things."', "|"), "quoted, single-line"),
            "folded block indicator": (STRICT_OK.replace('"Does things."', ">"), "quoted, single-line"),
            "name longer than 64": (_strict_skill(name=long_name), "1..64"),
            "name trailing hyphen": (_strict_skill(name="skill-"), "lowercase hyphenated slug"),
            "name double hyphen": (_strict_skill(name="my--skill"), "lowercase hyphenated slug"),
            "empty name": (STRICT_OK.replace("name: my-skill", "name:"), "quoted, single-line"),
            "quoted name with spaces": (_strict_skill(name='"my skill"'), "lowercase hyphenated slug"),
            "empty description": (STRICT_OK.replace('"Does things."', '""'), "1..1024"),
            "whitespace description": (STRICT_OK.replace('"Does things."', '"   "'), "1..1024"),
            "missing description": (STRICT_OK.replace('description: "Does things."\n', ""), "1..1024"),
            "description longer than 1024": (_strict_skill(description=long_description), "1..1024"),
            "version missing minor.patch": (STRICT_OK.replace("1.2.3", "1.2"), "major.minor.patch"),
            "version with leading zero": (STRICT_OK.replace("1.2.3", "01.2.3"), "major.minor.patch"),
            "version with v prefix": (STRICT_OK.replace("1.2.3", "v1.2.3"), "major.minor.patch"),
            "version with prerelease": (STRICT_OK.replace("1.2.3", "1.2.3-beta"), "major.minor.patch"),
            "missing version": (STRICT_OK.replace('  version: "1.2.3"\n', ""), "major.minor.patch"),
            "empty metadata mapping": ("---\nname: a\ndescription: b\nmetadata:\n---\nBody\n", "major.minor.patch"),
            "whitespace-only body": (STRICT_OK.replace("# Body", "   \n"), "must contain instructions"),
            "duplicate metadata mapping": (STRICT_OK.replace("metadata:\n", "metadata:\n  extra: x\nmetadata:\n"), "duplicate metadata mapping"),
            "duplicate metadata key": (STRICT_OK.replace('  tags: "a, b"', '  version: "9.9.9"\n  tags: "a, b"'), "duplicate frontmatter field: version"),
            "unquoted comment after a plain name": (STRICT_OK.replace("name: my-skill", "name: my-skill # c"), "quoted, single-line"),
        }
        for label, (text, message) in cases.items():
            with self.subTest(case=label):
                with self.assertRaisesRegex(FormatError, message):
                    parse_strict(text)

    def test_accepted_quoted_values_optional_fields_and_boundaries(self):
        cases = {
            "unquoted description": (STRICT_OK.replace('"Does things."', "Does things."), "description", "Does things."),
            "single-quoted description": (STRICT_OK.replace('"Does things."', "'Does things.'"), "description", "Does things."),
            "single-quoted escaped apostrophe": (STRICT_OK.replace('"Does things."', "'Doesn''t'"), "description", "Doesn't"),
            "double-quoted escaped quote": (STRICT_OK.replace('"Does things."', '"Does \\"things\\"."'), "description", 'Does "things".'),
            "double-quoted unicode escape": (STRICT_OK.replace('"Does things."', '"Does \\u0041"'), "description", "Does A"),
            "quoted colon-space": (STRICT_OK.replace('"Does things."', '"Does: things"'), "description", "Does: things"),
            "quoted hash": (STRICT_OK.replace('"Does things."', '"Does # things"'), "description", "Does # things"),
            "single-quoted colon-space": (STRICT_OK.replace('"Does things."', "'Does: things'"), "description", "Does: things"),
            "single-quoted hash": (STRICT_OK.replace('"Does things."', "'Does # things'"), "description", "Does # things"),
            "unquoted colon without space": (STRICT_OK.replace('"Does things."', "http://x"), "description", "http://x"),
            "unquoted hash without space": (STRICT_OK.replace('"Does things."', "Does#things"), "description", "Does#things"),
            "quoted name": (STRICT_OK.replace("name: my-skill", 'name: "my-skill"'), "name", "my-skill"),
            "one-character name": (_strict_skill(name="a"), "name", "a"),
            "64-character name": (_strict_skill(name="a" * 64), "name", "a" * 64),
            "64-character hyphenated name": (
                _strict_skill(name="a" * 31 + "-" + "b" * 32),
                "name",
                "a" * 31 + "-" + "b" * 32,
            ),
            "one-character description": (_strict_skill(description='"x"'), "description", "x"),
            "1024-character description": (_strict_skill(description='"' + ("d" * 1024) + '"'), "description", "d" * 1024),
            "unquoted version": (STRICT_OK.replace('version: "1.2.3"', "version: 1.2.3"), "version", "1.2.3"),
            "zero version": (STRICT_OK.replace("1.2.3", "0.0.0"), "version", "0.0.0"),
        }
        for label, (text, key, expected) in cases.items():
            with self.subTest(case=label):
                fields, metadata, body = parse_strict(text)
                source = metadata if key == "version" else fields
                self.assertEqual(source[key], expected)
                self.assertEqual(body, "# Body")

        fields, metadata, body = parse_strict(
            _strict_skill(extra_top='license: MIT\ncompatibility: "py3: linux"\nallowed-tools: "Read # Write"')
        )
        self.assertEqual(fields["license"], "MIT")
        self.assertEqual(fields["compatibility"], "py3: linux")
        self.assertEqual(fields["allowed-tools"], "Read # Write")
        self.assertEqual(metadata["version"], "1.2.3")
        self.assertEqual(body, "# Body")

        fields, _, body = parse_strict(STRICT_OK.replace("\n", "\r\n"))
        self.assertEqual(fields["name"], "my-skill")
        self.assertEqual(body, "# Body")

        fields, _, body = parse_strict(_strict_skill(body="# Body"))
        self.assertEqual(fields["description"], "Does things.")
        self.assertEqual(body, "# Body")

        _, _, body = parse_strict(
            "---\nname: my-skill\ndescription: x\nmetadata:\n  version: 1.0.0\n---\n# Body"
        )
        self.assertEqual(body, "# Body")

        fields, _, _ = parse_strict(STRICT_OK.replace('description: "Does things."', 'description: "Does things."\n# comment\n'))
        self.assertEqual(fields["name"], "my-skill")


class MarkdownHelperTests(unittest.TestCase):
    SAMPLE = """---
name: x
---
# Title
intro

## Setup
setup body

### Nested
nested

## Setup extra
more

```
# not heading
## also not
```

## After
end
"""

    def test_body_start(self):
        cases = {
            "after frontmatter": (self.SAMPLE, 4),
            "no frontmatter": ("# Title\n", 1),
            "empty": ("", 1),
            "bom": ("\ufeff" + self.SAMPLE, 4),
            "crlf": ("---\r\nname: x\r\n---\r\n# Title", 4),
            "unclosed frontmatter is all body": ("---\nname: x\n# Title", 1),
            "dots closer": ("---\nname: x\n...\n# Title", 4),
            "trailing spaces on delimiters": ("---  \nname: x\n---  \n# Title", 4),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(case=label):
                self.assertEqual(body_start(text), expected)

    def test_a_code_block_that_shows_a_fence_does_not_hide_the_title(self):
        body = "````md\n```\n# Shown\n````\n\n# Real\n\nThe text.\n```sh\nls\n```\nMore.\n"
        self.assertEqual(first_heading(body), "Real")
        self.assertEqual(first_paragraph(body), "The text.")

    def test_first_heading_and_paragraph(self):
        heading_cases = {
            "skips fenced hash lines": ("```\n# not a heading\n```\n# Real\n", "Real"),
            "tilde fence": ("~~~\n# no\n~~~\n# Yes", "Yes"),
            "skips h2 until h1": ("## Not h1\n# Yes", "Yes"),
            "empty h1 stops the scan": ("# \n# Real", None),
            "indented hash is not an h1": ("  # Indented", None),
            "hash without space is not an h1": ("#NoSpace\n# Real", "Real"),
            "missing heading": ("Just a paragraph.", None),
        }
        for label, (body, expected) in heading_cases.items():
            with self.subTest(case=label):
                self.assertEqual(first_heading(body), expected)

        paragraph_cases = {
            "joins continued lines": ("Hello\nworld\n\nNext", 300, "Hello world"),
            "stops at a blank line": ("Hello\n\nworld", 300, "Hello"),
            "skips heading list table quote and fence": (
                "# H\n\n- item\n\n| table |\n\n> quote\n\n```\ncode\n```\n\nHello world",
                300,
                "Hello world",
            ),
            "skips numbered lists": ("1. item\n\nHello", 300, "Hello"),
            "limit exact length is unchanged": ("abcde", 5, "abcde"),
            "limit truncates with ellipsis": ("abcdef", 5, "abcd\u2026"),
            "limit strips before the ellipsis": ("abcd efgh", 6, "abcd\u2026"),
            "default limit is 300": ("w" * 301, 300, ("w" * 299) + "\u2026"),
        }
        for label, (body, limit, expected) in paragraph_cases.items():
            with self.subTest(case=label):
                self.assertEqual(first_paragraph(body, limit=limit), expected)
        truncated = first_paragraph("word " * 200, limit=50)
        self.assertTrue(truncated.endswith("\u2026"))
        self.assertLessEqual(len(truncated), 50)

    def test_extract_headings_skips_frontmatter_and_fences(self):
        headings = extract_headings(self.SAMPLE)
        self.assertEqual(
            headings,
            [
                {"level": 1, "title": "Title", "line": 4},
                {"level": 2, "title": "Setup", "line": 7},
                {"level": 3, "title": "Nested", "line": 10},
                {"level": 2, "title": "Setup extra", "line": 13},
                {"level": 2, "title": "After", "line": 21},
            ],
        )
        cases = {
            "atx variants": (
                "# H1\n##H2nospace\n   ### Three\n    # fourspaces\n# Closed #\n#\n##\n# #\n####### too many\n",
                [
                    {"level": 1, "title": "H1", "line": 1},
                    {"level": 3, "title": "Three", "line": 3},
                    {"level": 1, "title": "Closed", "line": 5},
                ],
            ),
            "tilde fence": (
                "~~~\n# no\n~~~\n# yes\n",
                [{"level": 1, "title": "yes", "line": 4}],
            ),
            "longer fence": (
                "````\n```\n# no\n````\n# yes\n",
                [{"level": 1, "title": "yes", "line": 5}],
            ),
            "info string fence": (
                "```python\n# no\n```\n# yes\n",
                [{"level": 1, "title": "yes", "line": 4}],
            ),
            "indented fence": (
                "   ```\n# no\n   ```\n# yes\n",
                [{"level": 1, "title": "yes", "line": 4}],
            ),
            "unclosed fence swallows later headings": (
                "```\n# no\n# still no\n",
                [],
            ),
            "setext headings are ignored": (
                "Title\n=====\n",
                [],
            ),
            "frontmatter hashes are ignored": (
                "---\n# not\n---\n# yes\n",
                [{"level": 1, "title": "yes", "line": 4}],
            ),
            "closing hashes need a preceding space": (
                "## Title ##\n## Title#\n",
                [
                    {"level": 2, "title": "Title", "line": 1},
                    {"level": 2, "title": "Title#", "line": 2},
                ],
            ),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(case=label):
                self.assertEqual(extract_headings(text), expected)

    def test_extract_section_exact_case_insensitive_substring_and_miss(self):
        exact = extract_section(self.SAMPLE, "Setup")
        self.assertEqual(exact["title"], "Setup")
        self.assertEqual(exact["level"], 2)
        self.assertEqual(exact["line"], 7)
        self.assertEqual(exact["content"], "## Setup\nsetup body\n\n### Nested\nnested")

        cases = {
            "case-insensitive exact": ("setup", "Setup"),
            "substring": ("extra", "Setup extra"),
            "nested heading": ("Nested", "Nested"),
            "h1 includes nested sections": ("Title", "Title"),
        }
        for label, (query, title) in cases.items():
            with self.subTest(case=label):
                section = extract_section(self.SAMPLE, query)
                self.assertIsNotNone(section)
                self.assertEqual(section["title"], title)

        self.assertEqual(
            extract_section(self.SAMPLE, "Title")["content"].splitlines()[0],
            "# Title",
        )
        self.assertIsNone(extract_section(self.SAMPLE, "missing"))
        self.assertIsNone(extract_section(self.SAMPLE, "  "))
        preferred = extract_section("# Setup Guide\n\na\n\n# Setup\n\nb\n", "Setup")
        self.assertEqual(preferred["title"], "Setup")
        first_substr = extract_section("# Setup Guide\n\na\n\n# Other Setup\n\nb\n", "Setup")
        self.assertEqual(first_substr["title"], "Setup Guide")
        self.assertEqual(
            extract_section("# Setup Guide\n\nx\n", "GUIDE")["title"],
            "Setup Guide",
        )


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

    def test_exact_case_insensitive_fuzzy_and_no_match(self):
        headings = ["Setup Guide", "Details"]
        cases = {
            "exact": ("Setup Guide", ["Setup Guide"]),
            "case-insensitive": ("setup guide", ["Setup Guide"]),
            "fuzzy": ("Setp Guide", ["Setup Guide"]),
            "no match": ("zzzzzz", []),
            "empty headings": ("Setup", []),
        }
        for label, (query, expected) in cases.items():
            with self.subTest(case=label):
                source = [] if label == "empty headings" else headings
                self.assertEqual(suggest_sections(query, source), expected)


if __name__ == "__main__":
    unittest.main()
