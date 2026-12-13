"""Tests for the managed Antigravity CLI (agy) setup integration."""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.cli import _build_parser  # noqa: E402
from poneglyph.setup import config  # noqa: E402


class AntigravitySetupTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name).resolve() / "gemini"
        self.spec = config.LaunchSpec(
            "python", ("-I", "C:/tools/poneglyph-bootstrap.py"), {}
        )
        environment = {"GEMINI_HOME": str(self.root)}
        self._environment = patch.dict(os.environ, environment, clear=False)
        self._environment.start()
        self.addCleanup(self._environment.stop)

    def _write_mcp(self, payload: dict) -> Path:
        path = self.root / "config" / "mcp_config.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_new_plan_uses_shared_mcp_and_always_on_rule(self) -> None:
        config_plan, rules_plan = config._agy_plan(self.spec)

        self.assertEqual(config_plan.path, self.root / "config" / "mcp_config.json")
        payload = json.loads(config_plan.content)
        self.assertEqual(payload["mcpServers"]["poneglyph"], self.spec.registration())
        self.assertEqual(rules_plan.path, self.root / "GEMINI.md")
        self.assertIn(config._BEGIN_MARKER.encode(), rules_plan.content)
        self.assertNotIn(b"---", rules_plan.content)

    def test_plan_preserves_unrelated_configuration_and_cwd(self) -> None:
        registration = self.spec.registration()
        registration["cwd"] = "C:/work"
        path = self._write_mcp(
            {
                "theme": "dark",
                "mcpServers": {
                    "other": {"command": "unrelated", "args": ["--stay"]},
                    "poneglyph": registration,
                },
            }
        )
        original = path.read_bytes()

        config_plan, _ = config._agy_plan(self.spec)
        payload = json.loads(config_plan.content)

        self.assertEqual(config_plan.content, original)
        self.assertEqual(payload["theme"], "dark")
        self.assertEqual(payload["mcpServers"]["other"]["command"], "unrelated")
        self.assertEqual(payload["mcpServers"]["poneglyph"]["cwd"], "C:/work")

    def test_plan_appends_rule_without_replacing_user_text(self) -> None:
        rules = self.root / "GEMINI.md"
        rules.parent.mkdir(parents=True)
        rules.write_bytes(b"# mine\n")

        _, rules_plan = config._agy_plan(self.spec)
        text = rules_plan.content.decode("utf-8")

        self.assertTrue(text.startswith("# mine\n"))
        self.assertEqual(text.count(config._BEGIN_MARKER), 1)
        self.assertIn(config._END_MARKER, text)

    def test_plan_rejects_malformed_json(self) -> None:
        path = self._write_mcp({})
        path.write_text("{", encoding="utf-8")

        with self.assertRaisesRegex(config.SetupConflict, "malformed JSON"):
            config._agy_plan(self.spec)
        self.assertEqual(path.read_text(encoding="utf-8"), "{")

    def test_plan_rejects_incompatible_registration(self) -> None:
        path = self._write_mcp(
            {"mcpServers": {"poneglyph": {"serverUrl": "https://example.test"}}}
        )
        original = path.read_bytes()

        with self.assertRaisesRegex(config.SetupConflict, "mcpServers.poneglyph"):
            config._agy_plan(self.spec)
        self.assertEqual(path.read_bytes(), original)

        path.write_bytes(
            json.dumps(
                {
                    "mcpServers": {
                        "poneglyph": {"disabled": True, "command": "agy", "args": []}
                    }
                }
            ).encode("utf-8")
        )
        with self.assertRaisesRegex(config.SetupConflict, "mcpServers.poneglyph"):
            config._agy_plan(self.spec)

    def test_plan_migrates_recognized_brain_and_leaves_it_when_target_exists(self) -> None:
        legacy = self.spec.registration()
        legacy["cwd"] = "D:/legacy"
        path = self._write_mcp(
            {
                "mcpServers": {
                    "brain": legacy,
                    "other": {"serverUrl": "https://example.test"},
                }
            }
        )

        config_plan, _ = config._agy_plan(self.spec)
        payload = json.loads(config_plan.content)

        self.assertNotIn("brain", payload["mcpServers"])
        self.assertEqual(payload["mcpServers"]["poneglyph"]["cwd"], "D:/legacy")
        self.assertEqual(
            payload["mcpServers"]["poneglyph"]["command"], self.spec.command
        )
        self.assertEqual(
            payload["mcpServers"]["other"], {"serverUrl": "https://example.test"}
        )

        both = self.spec.registration()
        path.write_text(
            json.dumps({"mcpServers": {"poneglyph": both, "brain": both}}),
            encoding="utf-8",
        )
        original = path.read_bytes()
        config_plan, _ = config._agy_plan(self.spec)
        kept = json.loads(config_plan.content)
        self.assertEqual(config_plan.content, original)
        self.assertIn("brain", kept["mcpServers"])

    def test_configure_is_idempotent_and_writes_both_skills(self) -> None:
        status, path, note = config._configure_agy(self.spec, dry_run=True)
        self.assertEqual(status, "would configure")
        self.assertEqual(path, self.root / "config" / "mcp_config.json")
        self.assertIsNone(note)
        self.assertFalse(path.exists())

        status, _, _ = config._configure_agy(self.spec, dry_run=False)
        self.assertEqual(status, "configured")
        rules = (self.root / "GEMINI.md").read_text(encoding="utf-8")
        self.assertIn(config._BEGIN_MARKER, rules)

        plans = config._skill_file_plans("agy")
        self.assertEqual(
            plans[0].path,
            self.root / "antigravity-cli" / "skills" / "poneglyph" / "SKILL.md",
        )
        self.assertIn(
            self.root / "config" / "skills" / "poneglyph" / "SKILL.md",
            [plan.path for plan in plans],
        )
        skill_status, skill_path = config._configure_skill_client(
            "agy",
            "agy",
            dry_run=False,
            legacy_profiles=(None, None),
            file_plans=plans,
        )
        self.assertEqual(skill_status, "configured")
        self.assertEqual(skill_path, plans[0].path)
        for skill in (
            self.root / "antigravity-cli" / "skills" / "poneglyph" / "SKILL.md",
            self.root / "config" / "skills" / "poneglyph" / "SKILL.md",
        ):
            text = skill.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---\nname: poneglyph\n"))
            self.assertIn("description:", text)

        status, _, _ = config._configure_agy(self.spec, dry_run=False)
        plans = config._skill_file_plans("agy")
        skill_status, _ = config._configure_skill_client(
            "agy",
            "agy",
            dry_run=False,
            legacy_profiles=(None, None),
            file_plans=plans,
        )
        self.assertEqual(status, "already configured")
        self.assertEqual(skill_status, "already configured")

    def test_find_agy_uses_binary_or_antigravity_home(self) -> None:
        with patch.object(config.shutil, "which", return_value="C:/tools/agy.exe"):
            self.assertEqual(config._find_agy(), "C:/tools/agy.exe")

        with patch.object(config.shutil, "which", return_value=None):
            self.assertIsNone(config._find_agy())
            (self.root / "config").mkdir(parents=True)
            self.assertIsNone(config._find_agy())
            cli_home = self.root / "antigravity-cli"
            cli_home.mkdir()
            self.assertEqual(config._find_agy(), str(self.root))
            cli_home.rmdir()
            self.assertIsNone(config._find_agy())
            (self.root / "antigravity").mkdir()
            self.assertEqual(config._find_agy(), str(self.root))
            selected, executables = config._selected_clients(["agy"])

        self.assertEqual(selected, ["agy"])
        self.assertEqual(executables["agy"], str(self.root))

    def test_setup_writes_mcp_rule_and_skills_and_removes_publisher(self) -> None:
        write_root = str(self.root / "publish-root")
        publisher = config.build_launch_spec(
            mcp_args=("--write-root", write_root, "--allow-publish")
        )
        path = self._write_mcp(
            {
                "mcpServers": {
                    "poneglyph-publisher": publisher.registration(),
                    "other": {"command": "unrelated", "args": []},
                }
            }
        )
        rules = self.root / "GEMINI.md"
        rules.write_text("keep this\n", encoding="utf-8")

        with patch.object(config, "verify_server"), patch.object(
            config, "_selected_clients", return_value=(["agy"], {"agy": "agy"})
        ), contextlib.redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(config.run_setup(["agy"]), 0)
        printed = stdout.getvalue()
        self.assertIn("agy: configured", printed)
        self.assertIn("agy: skill configured", printed)
        self.assertIn("antigravity-cli", printed)

        payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(
            payload["mcpServers"]["poneglyph"],
            config.build_launch_spec().registration(),
        )
        self.assertEqual(payload["mcpServers"]["other"]["command"], "unrelated")
        self.assertNotIn("poneglyph-publisher", payload["mcpServers"])
        self.assertTrue(rules.read_text(encoding="utf-8").startswith("keep this\n"))
        self.assertTrue(
            (self.root / "antigravity-cli" / "skills" / "poneglyph" / "SKILL.md").is_file()
        )
        self.assertTrue(
            (self.root / "config" / "skills" / "poneglyph" / "SKILL.md").is_file()
        )

        before = {
            item.relative_to(self.root): item.read_bytes()
            for item in self.root.rglob("*")
            if item.is_file()
        }
        with patch.object(config, "verify_server"), patch.object(
            config, "_selected_clients", return_value=(["agy"], {"agy": "agy"})
        ), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(config.run_setup(["agy"]), 0)
        after = {
            item.relative_to(self.root): item.read_bytes()
            for item in self.root.rglob("*")
            if item.is_file()
        }
        self.assertEqual(before, after)

    def test_custom_skill_blocks_setup_before_mcp_changes(self) -> None:
        path = self._write_mcp({"mcpServers": {"other": {"command": "stay", "args": []}}})
        original = path.read_bytes()
        skill = self.root / "antigravity-cli" / "skills" / "poneglyph" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("custom skill", encoding="utf-8")

        with patch.object(config, "verify_server"), patch.object(
            config, "_selected_clients", return_value=(["agy"], {"agy": "agy"})
        ), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(config.run_setup(["agy"]), 2)

        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(skill.read_text(encoding="utf-8"), "custom skill")
        self.assertFalse((self.root / "GEMINI.md").exists())
        self.assertFalse(
            (self.root / "config" / "skills" / "poneglyph" / "SKILL.md").exists()
        )

    def test_cli_accepts_agy_client(self) -> None:
        args = _build_parser().parse_args(["setup", "--client", "agy", "--dry-run"])
        self.assertEqual(args.client, ["agy"])
        self.assertTrue(args.dry_run)
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            _build_parser().parse_args(["setup", "--client", "antigravity"])

    def test_auto_detection_names_agy_when_nothing_is_installed(self) -> None:
        found = {name: None for name in config._CLIENTS}
        with patch.object(config, "_find_executables", return_value=found):
            with self.assertRaisesRegex(config.SetupError, r"Antigravity CLI \(agy\)"):
                config._selected_clients(["auto"])


if __name__ == "__main__":
    unittest.main()
