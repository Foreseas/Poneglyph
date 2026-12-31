"""Direct tests for the skill catalog index helpers."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import __version__  # noqa: E402
from poneglyph.skill_index import (  # noqa: E402
    INDEX_SCHEMA_VERSION,
    build_skill_index,
    estimate_tokens,
    skill_sections,
)


class EstimateTokensTests(unittest.TestCase):
    def test_ceil_bytes_over_four(self):
        cases = {
            "zero": (0, 0),
            "one": (1, 1),
            "three": (3, 1),
            "four": (4, 1),
            "five": (5, 2),
            "eight": (8, 2),
            "large": (1_000_003, 250_001),
        }
        for label, (size, expected) in cases.items():
            with self.subTest(case=label):
                self.assertEqual(estimate_tokens(size), expected)
                self.assertEqual(estimate_tokens(size), (size + 3) // 4)


class SkillSectionsTests(unittest.TestCase):
    def test_frontmatter_fences_and_heading_rules(self):
        cases = {
            "frontmatter block skipped": (
                "---\nname: x\n## not a section\n---\n## Real\n",
                ["Real"],
            ),
            "unclosed frontmatter is scanned as body": (
                "---\nname: x\n## Hidden?\n## Also\n",
                ["Hidden?", "Also"],
            ),
            "content without frontmatter": (
                "# Title\n## Alpha\n### Nested\n## Beta\n",
                ["Alpha", "Beta"],
            ),
            "crlf line endings": (
                "## Alpha\r\n## Beta\r\n",
                ["Alpha", "Beta"],
            ),
            "empty or whitespace-only title ignored": (
                "## \n##   \n## Real\n",
                ["Real"],
            ),
            "h3 and h1 ignored": (
                "### Nested\n# Title\n## Keep\n",
                ["Keep"],
            ),
            "hashes without a trailing space ignored": (
                "##Title\n## Keep\n",
                ["Keep"],
            ),
            "backtick fence hides headings": (
                "## A\n```\n## Hidden\n```\n## B\n",
                ["A", "B"],
            ),
            "tilde fence hides headings": (
                "## A\n~~~\n## Hidden\n~~~\n## B\n",
                ["A", "B"],
            ),
            "fence longer than three characters": (
                "## A\n`````\n## Hidden\n`````\n## B\n",
                ["A", "B"],
            ),
            "fence with up to three leading spaces": (
                "## A\n   ```\n## Hidden\n   ```\n## B\n",
                ["A", "B"],
            ),
            "info string opens a fence": (
                "## A\n```python\n## Hidden\n```\n## B\n",
                ["A", "B"],
            ),
            "shorter closing fence does not close": (
                "````\n## Hidden\n```\n## Still hidden\n````\n## After\n",
                ["After"],
            ),
            "different fence character does not close": (
                "```\n## Hidden\n~~~\n## Still hidden\n```\n## After\n",
                ["After"],
            ),
            "closing fence with trailing text does not close": (
                "```\n## Hidden\n``` extra\n## Still hidden\n```\n## After\n",
                ["After"],
            ),
            "longer closing fence does close": (
                "```\n## Hidden\n````\n## After\n",
                ["After"],
            ),
            "unclosed fence hides the rest of the document": (
                "## A\n```\n## Hidden\n## Still hidden\n",
                ["A"],
            ),
            "four-space indented fence is not a fence": (
                "    ```\n## Visible\n    ```\n## After\n",
                ["Visible", "After"],
            ),
        }
        for label, (text, expected) in cases.items():
            with self.subTest(case=label):
                self.assertEqual(skill_sections(text), expected)


class FakeCatalog:
    """In-memory browse/open stand-in that records paging and fingerprint use."""

    def __init__(self, skills, catalog_fingerprint):
        self.skills = list(skills)
        self.catalog_fingerprint = catalog_fingerprint
        self.browse_calls = []
        self.open_calls = []
        self._opened = {item["id"]: item for item in self.skills}

    def browse(self, *, limit, offset):
        self.browse_calls.append({"limit": limit, "offset": offset})
        page = self.skills[offset:offset + limit]
        next_offset = offset + len(page)
        return {
            "skills": [
                {"id": item["id"], "fingerprint": item["fingerprint"]}
                for item in page
            ],
            "next_offset": next_offset if next_offset < len(self.skills) else None,
            "catalog_fingerprint": self.catalog_fingerprint,
        }

    def open(self, skill_id, *, fingerprint=None):
        self.open_calls.append({"id": skill_id, "fingerprint": fingerprint})
        item = self._opened[skill_id]
        return {
            "id": item["id"],
            "version": item["version"],
            "fingerprint": item["fingerprint"],
            "content": item["content"],
            "tags": list(item["tags"]),
            "requires": list(item["requires"]),
            "resources": [dict(resource) for resource in item["resources"]],
        }


class FakeService:
    def __init__(self, catalog):
        self._catalog = catalog
        self.catalog_calls = 0

    def catalog(self):
        self.catalog_calls += 1
        return self._catalog


def _skill(skill_id, *, content, resources=None, fingerprint=None, version="1.0.0"):
    return {
        "id": skill_id,
        "version": version,
        "fingerprint": fingerprint or f"{skill_id}-fp",
        "content": content,
        "tags": ["alpha", "beta"],
        "requires": ["code-reading"],
        "resources": resources or [],
    }


class BuildSkillIndexTests(unittest.TestCase):
    def test_pages_sorts_and_projects_open_payloads(self):
        catalog_fingerprint = "catalog-fp-from-pages"
        skills = []
        for index in range(105):
            skill_id = f"skill-{104 - index:03d}"
            content = f"# {skill_id}\n\n## Body\n"
            resources = []
            if skill_id == "skill-000":
                content = "# Größe\n\n## Übersicht\n\nText with ✓.\n"
                resources = [
                    {
                        "path": "references/z.md",
                        "bytes": 4,
                        "sha256": "z" * 64,
                        "encoding": "utf-8",
                    },
                    {
                        "path": "references/a.md",
                        "bytes": 7,
                        "sha256": "a" * 64,
                        "extra": True,
                    },
                ]
            skills.append(_skill(skill_id, content=content, resources=resources))

        catalog = FakeCatalog(skills, catalog_fingerprint)
        service = FakeService(catalog)
        index = build_skill_index(service)

        self.assertEqual(service.catalog_calls, 1)
        self.assertEqual(
            [call["offset"] for call in catalog.browse_calls],
            [0, 100],
        )
        self.assertTrue(all(call["limit"] == 100 for call in catalog.browse_calls))
        self.assertEqual(index["schema_version"], INDEX_SCHEMA_VERSION)
        self.assertEqual(index["generator"], f"poneglyph {__version__}")
        self.assertEqual(index["catalog_fingerprint"], catalog_fingerprint)
        self.assertEqual(index["total"], 105)
        self.assertEqual(
            index["est_tokens_method"],
            "ceil(bytes / 4) of the SKILL.md returned by skill_open",
        )
        ids = [skill["id"] for skill in index["skills"]]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(ids[0], "skill-000")
        self.assertEqual(ids[-1], "skill-104")

        opened_ids = [call["id"] for call in catalog.open_calls]
        self.assertEqual(opened_ids, ids)
        for call, skill in zip(catalog.open_calls, index["skills"]):
            self.assertEqual(call["fingerprint"], skill["fingerprint"])
            self.assertEqual(call["fingerprint"], f"{skill['id']}-fp")

        first = index["skills"][0]
        first_content = "# Größe\n\n## Übersicht\n\nText with ✓.\n"
        self.assertEqual(first["bytes"], len(first_content.encode("utf-8")))
        self.assertNotEqual(first["bytes"], len(first_content))
        self.assertEqual(first["est_tokens"], estimate_tokens(first["bytes"]))
        self.assertEqual(first["sections"], ["Übersicht"])
        self.assertEqual(first["resources"], [
            {"path": "references/a.md", "bytes": 7, "sha256": "a" * 64},
            {"path": "references/z.md", "bytes": 4, "sha256": "z" * 64},
        ])
        for skill in index["skills"]:
            self.assertEqual(skill["est_tokens"], estimate_tokens(skill["bytes"]))
            self.assertEqual(set(skill), {
                "id", "version", "fingerprint", "bytes", "est_tokens", "tags",
                "requires", "resources", "sections",
            })
            paths = [item["path"] for item in skill["resources"]]
            self.assertEqual(paths, sorted(paths))
            for resource in skill["resources"]:
                self.assertEqual(set(resource), {"path", "bytes", "sha256"})

    def test_empty_catalog_keeps_schema_fields(self):
        catalog = FakeCatalog([], "empty-fp")
        index = build_skill_index(FakeService(catalog))
        self.assertEqual(catalog.browse_calls, [{"limit": 100, "offset": 0}])
        self.assertEqual(catalog.open_calls, [])
        self.assertEqual(index["schema_version"], INDEX_SCHEMA_VERSION)
        self.assertEqual(index["catalog_fingerprint"], "empty-fp")
        self.assertEqual(index["total"], 0)
        self.assertEqual(index["skills"], [])
        self.assertIn("est_tokens_method", index)


if __name__ == "__main__":
    unittest.main()
