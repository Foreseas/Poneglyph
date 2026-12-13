"""Helpers for fleet-index tests: an isolated config, var dir and sample sources."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "src"


def cli_command() -> list:
    """Command line of the CLI that works on every platform (no shell wrapper)."""
    return [sys.executable, "-m", "poneglyph"]


def cli_env(**extra: str) -> dict:
    """Environment for a CLI subprocess: the current one plus the checkout on PYTHONPATH."""
    env = dict(os.environ, **extra)
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(SRC), env.get("PYTHONPATH", "")]))
    return env


WORKFLOW_SKILL = """---
name: routine-cheap-gate-and-backoff
description: >-
  use this on any scheduled routine or recurring polling job before
  calling an LLM, to run a cheap deterministic pre-check.
---
# Routine Cheap Gate & Blockade Backoff

Save tokens and prevent repeated empty or blocked runs.
"""

LIBRARY_SKILL = """---
name: design-backoff-and-timeouts
description: "Set timeouts and retry with exponential backoff and jitter."
metadata:
  version: "1.0.0"
  tags: "retries, timeouts, resilience"
  example-task: "Add retries to an HTTP client"
---

# Backoff

Retry budget, jitter, deadlines.
"""

GUIDE = """# Wardrobe guide

This guide helps with choosing clothing for travel.

## Rules
- no purchases without approval
"""

NESTED_SKILL = """---
name: Fancy_Skill Name
title: Fancy skill
category: [ops, routines]
tags:
  - alpha
  - beta
metadata:
    version: 2
---
Body text about zebra crossings.
"""


class FleetTestCase(unittest.TestCase):
    """Creates sources under a temp dir and points PONEGLYPH_CONFIG/VAR at it."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name)
        self.workflows = self.tmp / "workflows"
        self.library = self.tmp / "library"
        self.guides = self.tmp / "guides"
        self.write(self.workflows / "routine-cheap-gate-and-backoff" / "SKILL.md", WORKFLOW_SKILL)
        self.write(self.library / "design-backoff-and-timeouts" / "SKILL.md", LIBRARY_SKILL)
        self.write(self.guides / "wardrobe.md", GUIDE)
        self.write(self.guides / "wardrobe.md.bak-2026", "old backup")
        self.write(self.guides / "_archiv" / "old.md", "# Old\n\narchived")
        self.config = self.tmp / "sources.json"
        self.write_config([
            {"name": "workflows", "path": str(self.workflows), "kind": "skill", "category": "workflow"},
            {"name": "library", "path": str(self.library), "kind": "skill", "category": "library",
             "patterns": ["*/SKILL.md"]},
            {"name": "handbooks", "path": str(self.guides), "kind": "guide", "category": "handbook",
             "patterns": ["*.md"], "exclude": ["*.bak*", "_*"]},
            {"name": "missing", "path": str(self.tmp / "does-not-exist"), "kind": "knowledge"},
        ])
        self.var = self.tmp / "var"
        env = patch.dict(os.environ, {"PONEGLYPH_CONFIG": str(self.config), "PONEGLYPH_VAR": str(self.var),
                                      "PONEGLYPH_CONFIG_DIR": str(self.tmp / "user-config"),
                                      "PONEGLYPH_EXTRA_SOURCES": ""})
        env.start()
        self.addCleanup(env.stop)

    def write(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
        return path

    def write_config(self, sources: list) -> None:
        self.config.write_text(json.dumps({"sources": sources}), encoding="utf-8")
