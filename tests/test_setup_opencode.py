"""Tests for the managed OpenCode setup integration."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.setup import config  # noqa: E402


class OpenCodeSetupTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name).resolve() / "opencode"
        self.spec = config.LaunchSpec(
            "python", ("-I", "C:/tools/poneglyph-bootstrap.py"), {}
        )
        environment = {"OPENCODE_CONFIG_DIR": str(self.root)}
        self._environment = patch.dict(os.environ, environment, clear=False)
        self._environment.start()
        self.addCleanup(self._environment.stop)

    def _registration(self) -> dict:
        return {
            "type": "local",
            "command": [
                "python",
                "-I",
                "C:/tools/poneglyph-bootstrap.py",
            ],
            "enabled": True,
        }

    def test_new_plan_uses_native_global_paths(self) -> None:
        config_plan, instructions_plan = config._opencode_plan(self.spec)

        self.assertEqual(config_plan.path, self.root / "opencode.json")
        payload = json.loads(config_plan.content)
        self.assertEqual(payload["$schema"], "https://opencode.ai/config.json")
        self.assertEqual(payload["mcp"]["poneglyph"], self._registration())
        expected_instructions = self.root / ".poneglyph" / "instructions.md"
        self.assertEqual(payload["instructions"], [str(expected_instructions)])
        self.assertEqual(instructions_plan.path, expected_instructions)
        self.assertIn(config._BEGIN_MARKER.encode(), instructions_plan.content)

    def test_plan_preserves_unrelated_json_configuration(self) -> None:
        self.root.mkdir(parents=True)
        path = self.root / "opencode.json"
        path.write_text(
            json.dumps(
                {
                    "model": "example/model",
                    "instructions": ["existing.md"],
                    "mcp": {"other": {"enabled": False}},
                }
            ),
            encoding="utf-8",
        )

        config_plan, _ = config._opencode_plan(self.spec)
        payload = json.loads(config_plan.content)

        self.assertEqual(payload["model"], "example/model")
        self.assertEqual(
            payload["instructions"],
            ["existing.md", str(self.root / ".poneglyph" / "instructions.md")],
        )
        self.assertEqual(payload["mcp"]["other"], {"enabled": False})
        self.assertEqual(payload["mcp"]["poneglyph"], self._registration())

    def test_plan_uses_existing_higher_priority_jsonc(self) -> None:
        self.root.mkdir(parents=True)
        path = self.root / "opencode.jsonc"
        path.write_text('{"username": "tester"}\n', encoding="utf-8")

        config_plan, _ = config._opencode_plan(self.spec)

        self.assertEqual(config_plan.path, path)
        self.assertEqual(json.loads(config_plan.content)["username"], "tester")

    def test_new_target_preserves_effective_lower_layer_instructions(self) -> None:
        self.root.mkdir(parents=True)
        (self.root / "config.json").write_text(
            json.dumps({"instructions": ["lower.md"]}), encoding="utf-8"
        )

        config_plan, _ = config._opencode_plan(self.spec)
        payload = json.loads(config_plan.content)

        self.assertEqual(config_plan.path, self.root / "opencode.json")
        self.assertEqual(
            payload["instructions"],
            ["lower.md", str(self.root / ".poneglyph" / "instructions.md")],
        )

    def test_plan_preserves_comment_bearing_jsonc_as_conflict(self) -> None:
        self.root.mkdir(parents=True)
        path = self.root / "opencode.jsonc"
        path.write_text('{\n  // keep this comment\n  "mcp": {}\n}\n', encoding="utf-8")

        with self.assertRaisesRegex(config.SetupConflict, "comments or trailing commas"):
            config._opencode_plan(self.spec)

    def test_plan_rejects_incompatible_registration_in_any_layer(self) -> None:
        self.root.mkdir(parents=True)
        path = self.root / "config.json"
        path.write_text(
            json.dumps({"mcp": {"poneglyph": {"type": "remote", "url": "https://example.test"}}}),
            encoding="utf-8",
        )

        with self.assertRaisesRegex(config.SetupConflict, "mcp.poneglyph"):
            config._opencode_plan(self.spec)

    def test_plan_rejects_malformed_instructions(self) -> None:
        self.root.mkdir(parents=True)
        path = self.root / "opencode.json"
        path.write_text(json.dumps({"instructions": "AGENTS.md"}), encoding="utf-8")

        with self.assertRaisesRegex(config.SetupConflict, "instructions"):
            config._opencode_plan(self.spec)

    def test_configure_writes_idempotent_config_policy_and_skill(self) -> None:
        status, path, note = config._configure_opencode(self.spec, dry_run=False)

        self.assertEqual(status, "configured")
        self.assertEqual(path, self.root / "opencode.json")
        self.assertIsNone(note)
        self.assertTrue(
            (self.root / ".poneglyph" / "instructions.md").is_file()
        )
        plans = config._skill_file_plans("opencode")
        skill_status, skill_path = config._configure_skill_client(
            "opencode",
            "opencode",
            dry_run=False,
            legacy_profiles=(None, None),
            file_plans=plans,
        )
        self.assertEqual(skill_status, "configured")
        self.assertEqual(skill_path, self.root / "skills" / "poneglyph" / "SKILL.md")

        status, _, _ = config._configure_opencode(self.spec, dry_run=False)
        plans = config._skill_file_plans("opencode")
        skill_status, _ = config._configure_skill_client(
            "opencode",
            "opencode",
            dry_run=False,
            legacy_profiles=(None, None),
            file_plans=plans,
        )
        self.assertEqual(status, "already configured")
        self.assertEqual(skill_status, "already configured")


class OpenCodeConfigRootTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.base = Path(self._tmp.name).resolve()
        self.home = self.base / "home"
        self.home.mkdir()
        self.xdg = self.base / "xdg"
        self.override = self.base / "custom-opencode"

    def _isolated_environment(self, **overrides: str | None) -> dict[str, str]:
        environment = {
            key: value
            for key, value in os.environ.items()
            if key not in {"OPENCODE_CONFIG_DIR", "XDG_CONFIG_HOME"}
        }
        environment["HOME"] = str(self.home)
        environment["USERPROFILE"] = str(self.home)
        # HOMEDRIVE/HOMEPATH of the host would name a different home than this one.
        environment.pop("HOMEDRIVE", None)
        environment.pop("HOMEPATH", None)
        for key, value in overrides.items():
            if value is None:
                environment.pop(key, None)
            else:
                environment[key] = value
        return environment

    def test_xdg_config_home_used_when_opencode_config_dir_unset(self) -> None:
        environment = self._isolated_environment(XDG_CONFIG_HOME=str(self.xdg))
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(config._opencode_root(), self.xdg / "opencode")
            config._validate_home_overrides()

    def test_opencode_config_dir_takes_precedence_over_xdg_config_home(self) -> None:
        environment = self._isolated_environment(
            OPENCODE_CONFIG_DIR=str(self.override),
            XDG_CONFIG_HOME=str(self.xdg),
        )
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(config._opencode_root(), self.override)
            config._validate_home_overrides()

    def test_falls_back_to_home_config_when_neither_override_is_set(self) -> None:
        environment = self._isolated_environment()
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(
                config._opencode_root(), self.home / ".config" / "opencode"
            )
            config._validate_home_overrides()

    def test_empty_xdg_config_home_falls_back_to_home_config(self) -> None:
        environment = self._isolated_environment(XDG_CONFIG_HOME="")
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(
                config._opencode_root(), self.home / ".config" / "opencode"
            )
            config._validate_home_overrides()

    def test_relative_xdg_config_home_is_rejected(self) -> None:
        environment = self._isolated_environment(XDG_CONFIG_HOME="relative/config")
        with patch.dict(os.environ, environment, clear=True):
            with self.assertRaisesRegex(
                config.SetupError, "XDG_CONFIG_HOME must be an absolute path"
            ):
                config._opencode_root()
            with self.assertRaisesRegex(
                config.SetupError, "XDG_CONFIG_HOME must be an absolute path"
            ):
                config._validate_home_overrides()

    def test_relative_xdg_config_home_is_ignored_when_opencode_config_dir_is_set(
        self,
    ) -> None:
        environment = self._isolated_environment(
            OPENCODE_CONFIG_DIR=str(self.override),
            XDG_CONFIG_HOME="relative/config",
        )
        with patch.dict(os.environ, environment, clear=True):
            self.assertEqual(config._opencode_root(), self.override)
            config._validate_home_overrides()


if __name__ == "__main__":
    unittest.main()
