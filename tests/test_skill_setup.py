"""Skill-only setup, legacy registration upgrades, and configuration preservation."""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.cli import main
from poneglyph.setup import config


class SkillSetupTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.kiro = self.root / "kiro"
        self.opencode = self.root / "opencode"
        environment = patch.dict(os.environ, {
            "KIRO_HOME": str(self.kiro), "OPENCODE_CONFIG_DIR": str(self.opencode),
            "PONEGLYPH_SKILL_ROOT": "", "PONEGLYPH_BRAIN_ROOT": "missing-old-corpus",
        })
        environment.start()
        self.addCleanup(environment.stop)
        self.spec = config.build_launch_spec()

    def run_setup(self, client, *, dry_run=False):
        with patch.object(config, "_selected_clients", return_value=([client], {client: client})), \
                contextlib.redirect_stdout(io.StringIO()):
            return config.run_setup([client], dry_run=dry_run)

    def test_clean_setup_is_previewable_and_idempotent_without_knowledge_roots(self):
        self.assertEqual(self.run_setup("kiro", dry_run=True), 0)
        self.assertFalse(self.kiro.exists())
        self.assertEqual(self.run_setup("kiro"), 0)
        before = {p.relative_to(self.kiro): p.read_bytes() for p in self.kiro.rglob("*") if p.is_file()}
        self.assertEqual(self.run_setup("kiro"), 0)
        after = {p.relative_to(self.kiro): p.read_bytes() for p in self.kiro.rglob("*") if p.is_file()}
        self.assertEqual(before, after)
        registration = json.loads((self.kiro / "settings/mcp.json").read_text())["mcpServers"]["poneglyph"]
        self.assertEqual(registration, self.spec.registration())
        self.assertTrue((self.kiro / "skills/poneglyph/SKILL.md").is_file())
        self.assertFalse((self.kiro / "agents").exists())

    def test_kiro_upgrades_old_publisher_and_retires_owned_agents(self):
        old_spec = config.build_launch_spec(mcp_args=("--write-root", str(self.root / "old"), "--allow-publish"))
        path = self.kiro / "settings/mcp.json"
        path.parent.mkdir(parents=True)
        other = {"command": "unrelated", "args": []}
        path.write_text(json.dumps({"mcpServers": {
            "poneglyph": old_spec.registration(), "poneglyph-publisher": old_spec.registration(), "other": other,
        }}))
        agent = self.kiro / "agents/poneglyph-web-researcher.json"
        agent.parent.mkdir()
        retired = b'{"generated": true}\n'
        agent.write_bytes(retired)
        hashes = {"kiro": {"poneglyph-web-researcher": [hashlib.sha256(retired).hexdigest()]}}
        with patch.object(config, "_RETIRED_AGENT_SHA256", hashes):
            self.assertEqual(self.run_setup("kiro"), 0)
        servers = json.loads(path.read_text())["mcpServers"]
        self.assertEqual(servers, {"poneglyph": self.spec.registration(), "other": other})
        self.assertFalse(agent.exists())

    def test_custom_skill_blocks_setup_before_registration_changes(self):
        skill = self.kiro / "skills/poneglyph/SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("My custom skill")
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(self.run_setup("kiro"), 2)
        self.assertEqual(skill.read_text(), "My custom skill")
        self.assertFalse((self.kiro / "settings/mcp.json").exists())

    def test_a_skill_file_of_the_installer_stays_as_it_is(self):
        """tools/install.py and `poneglyph setup` can both be used, in any order."""
        from poneglyph import installer
        program = self.root / "program"
        program.mkdir()
        skill = self.kiro / "skills/poneglyph/SKILL.md"
        skill.parent.mkdir(parents=True)
        text = installer.render_skill(installer.launcher_path(program))
        skill.write_bytes(text)
        with patch.dict(os.environ, {"PONEGLYPH_HOME": str(program)}):
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(self.run_setup("kiro"), 2)  # not recorded by an installation
            installer.write_manifest(program, {"format": installer.MANIFEST_FORMAT, "files": [
                {"path": str(skill), "sha256": hashlib.sha256(text).hexdigest()}]})
            self.assertEqual(self.run_setup("kiro"), 0)
            self.assertEqual(skill.read_bytes(), text)
            self.assertTrue((self.kiro / "settings/mcp.json").is_file())
            skill.write_bytes(text + b"\nMy note.\n")
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(self.run_setup("kiro"), 2)  # changed by the user since

    def test_the_text_of_released_versions_is_upgraded(self):
        self.assertEqual(self.run_setup("kiro"), 0)
        written = {path: path.read_bytes() for path in (self.kiro / "skills/poneglyph/SKILL.md", self.kiro / "steering/poneglyph.md")
                   if path.is_file()}
        self.assertTrue(written)
        self.assertIn(b"skill_find", b"".join(written.values()))
        # Texts of 0.2.0 to 0.2.6; the current one must be in the installer's list as well.
        self.assertIn("33441dc908700601028930689ebfbc19aa98c320fad45a16a7ea372b4483452c", config._PREVIOUS_COMMAND_SKILL_SHA256)
        from poneglyph.installer import SETUP_SKILL_SHA256
        self.assertIn(hashlib.sha256(config._COMMAND_SKILL.encode("utf-8")).hexdigest(), SETUP_SKILL_SHA256)
        self.assertLessEqual(set(config._PREVIOUS_COMMAND_SKILL_SHA256), SETUP_SKILL_SHA256)

    def test_opencode_upgrades_publisher_and_preserves_custom_skill_root(self):
        self.opencode.mkdir()
        path = self.opencode / "opencode.json"
        old = config._opencode_registration(config.build_launch_spec(
            mcp_args=("--write-root", str(self.root / "old"), "--allow-publish")))
        (self.root / "custom-skills").mkdir()
        old["environment"] = {"PONEGLYPH_SKILL_ROOT": str(self.root / "custom-skills")}
        path.write_text(json.dumps({"mcp": {"poneglyph": old, "other": {"enabled": False}}}))
        self.assertEqual(self.run_setup("opencode"), 0)
        servers = json.loads(path.read_text())["mcp"]
        self.assertEqual(servers["poneglyph"]["command"], [self.spec.command, *self.spec.args])
        self.assertEqual(servers["poneglyph"]["environment"], old["environment"])
        self.assertEqual(servers["other"], {"enabled": False})

    def test_removed_commands_fail_explicitly(self):
        for command in ("lookup", "search", "bundle", "compile", "expansion", "curate"):
            with self.subTest(command=command), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    main([command])
                self.assertEqual(raised.exception.code, 2)

    def test_installed_setup_migrates_only_its_recorded_source_checkout(self):
        checkout = self.root / "source checkout"
        package = self.root / "installed" / "poneglyph"
        installed = Mock()
        installed.locate_file.return_value = package
        installed.read_text.return_value = json.dumps({"dir_info": {}, "url": checkout.as_uri()})
        spec = config.LaunchSpec(self.spec.command, ("-I", str(package / "_mcp_bootstrap.py")), {})
        source = checkout / "src/poneglyph/_mcp_bootstrap.py"
        registration = {"type": "local", "enabled": True, "command": [
            spec.command, "-I", str(source), "--write-root", str(checkout / "old"), "--allow-publish",
        ]}
        with patch.object(config, "distribution", return_value=installed), \
                patch.object(config, "__file__", str(package / "setup/config.py")):
            migrated = config._opencode_migrated_registration(registration, spec)
            self.assertEqual(migrated, config._opencode_registration(spec))
            registration["command"][2] = str(self.root / "unrelated/src/poneglyph/_mcp_bootstrap.py")
            self.assertIsNone(config._opencode_migrated_registration(registration, spec))

    def test_install_origin_must_be_local_valid_and_belong_to_running_package(self):
        package = self.root / "installed" / "poneglyph"
        installed = Mock()
        installed.locate_file.return_value = package
        invalid = [
            None, "invalid json", "[]",
            json.dumps({"dir_info": {}, "url": "https://example.test/checkout"}),
            json.dumps({"dir_info": {}, "url": "file://other-host/checkout"}),
            json.dumps({"dir_info": {}, "url": "file:relative"}),
            json.dumps({"archive_info": {}, "url": self.root.as_uri()}),
        ]
        with patch.object(config, "distribution", return_value=installed), \
                patch.object(config, "__file__", str(package / "setup/config.py")):
            for raw in invalid:
                with self.subTest(raw=raw):
                    installed.read_text.return_value = raw
                    self.assertIsNone(config._installed_source_bootstrap())
            installed.read_text.return_value = json.dumps({"dir_info": {}, "url": self.root.as_uri()})
            installed.locate_file.return_value = self.root / "another-install/poneglyph"
            self.assertIsNone(config._installed_source_bootstrap())


if __name__ == "__main__":
    unittest.main()
