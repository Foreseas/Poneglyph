"""Shared cases for the MCP compatibility golden test.

write_compat_fixture builds a small, fixed skill root; CALLS lists the tool
calls whose complete results are pinned in tests/fixtures/mcp_compat/golden.json
(captured from Poneglyph 0.2.3 with tools/capture_mcp_golden.py). The catalog
is this fixture plus tests/fixtures/search-catalog, never the bundled library.
"""

from __future__ import annotations

from pathlib import Path

FIXTURE_SKILLS = {
    "compat-fixture-alpha": (
        "---\n"
        "name: compat-fixture-alpha\n"
        'description: "Alpha fixture for MCP compatibility (zorblequux retry budget)."\n'
        "metadata:\n"
        '  version: "2.1.0"\n'
        '  tags: "compat-fixture, retries, timeouts"\n'
        '  requires: "code-reading, shell"\n'
        '  example-task: "Add a zorblequux retry budget to the client"\n'
        '  resources: "references/notes.md, assets/blob.bin"\n'
        "---\n\n"
        "# Alpha\n\nRetry with jitter. Größe, naïve café – ✓\n"
    ),
    "compat-fixture-beta": (
        "---\n"
        "name: compat-fixture-beta\n"
        "description: Beta fixture about website caching and zorblequux headers.\n"
        "license: MIT\n"
        "compatibility: Any agent host\n"
        "metadata:\n"
        "  version: 0.1.0\n"
        "  tags: compat-fixture, caching\n"
        "---\n\n"
        "# Beta\n\nCache-Control and ETag notes.\n"
    ),
}
FIXTURE_FILES = {
    ("compat-fixture-alpha", "references/notes.md"): "Notes: Größe ✓\n".encode("utf-8"),
    ("compat-fixture-alpha", "assets/blob.bin"): bytes([0x89, 0x50, 0x4E, 0x47, 0xFF, 0x00, 0x80]),
}


def write_compat_fixture(root: Path) -> None:
    for name, text in FIXTURE_SKILLS.items():
        (root / name).mkdir(parents=True, exist_ok=True)
        (root / name / "SKILL.md").write_bytes(text.encode("utf-8"))
    for (name, relative), raw in FIXTURE_FILES.items():
        path = root / name / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)


CALLS = [
    ("skill_list", {}),
    ("skill_list", {"limit": 3, "offset": 2}),
    ("skill_list", {"tags": ["COMPAT-FIXTURE"]}),
    ("skill_list", {"tags": ["caching", "compat-fixture"], "limit": 1}),
    ("skill_search", {"query": "zorblequux"}),
    ("skill_search", {"query": "zorblequux retry", "tags": ["compat-fixture"]}),
    ("skill_search", {"query": "website design", "limit": 5}),
    ("skill_search", {"query": "responsive layout for mobile", "limit": 5}),
    ("skill_search", {"query": "prevent server side request forgery", "limit": 5}),
    ("skill_search", {"query": "retry with exponential backoff and jitter", "limit": 5}),
    ("skill_search", {"query": "how to", "limit": 3}),
    ("skill_search", {"query": "one-way hash for passwords", "limit": 3}),
    ("skill_search", {"query": "wie baue ich eine webseite", "limit": 3}),
    ("skill_search", {"query": "caching", "offset": 1, "limit": 2}),
    ("skill_open", {"id": "compat-fixture-alpha"}),
    ("skill_open", {"id": "compat-fixture-beta"}),
    ("skill_open", {"id": "compat-fixture-alpha", "resource": "references/notes.md"}),
    ("skill_open", {"id": "compat-fixture-alpha", "resource": "assets/blob.bin"}),
    ("skill_open", {"id": "design-websites"}),
    ("skill_open", {"id": "stabilize-flaky-tests"}),
    # Errors: plain-text tool results with exact messages.
    ("skill_open", {"id": "compat-fixture-alpha", "fingerprint": "0" * 64}),
    ("skill_open", {"id": "compat-fixture-alpha", "fingerprint": "ABC"}),
    ("skill_open", {"id": "compat-fixture-alpha", "resource": "SKILL.md"}),
    ("skill_open", {"id": "no-such-skill"}),
    ("skill_open", {"id": "Bad Id"}),
    ("skill_open", {}),
    ("skill_search", {}),
    ("skill_search", {"query": "   "}),
    ("skill_search", {"query": "!!!"}),
    ("skill_search", {"query": "x", "extra": 1}),
    ("skill_list", {"limit": 0}),
    ("skill_list", {"limit": True}),
    ("skill_list", {"offset": -1}),
    ("skill_list", {"tags": "caching"}),
    ("skill_list", {"tags": [""]}),
    ("skill_list", {"limit": None}),
]
