"""Integration surfaces for non-MCP hosts: tools export, skills index, print-config.

The exported schemas must be mechanical copies of the MCP tool definitions,
the index must be deterministic and consistent with ``skill_open``, and
``setup --print-config`` must never write, spawn, or touch host config.
"""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph import __version__, cli
from poneglyph.mcp.__main__ import build_server
from poneglyph.mcp.skill_tools import SkillToolset
from poneglyph.service import SkillService
from poneglyph.setup import config as setup_config
from poneglyph.setup.print_config import PRINT_CONFIG_CLIENTS, print_config_payload
from poneglyph.skill_index import INDEX_SCHEMA_VERSION, build_skill_index, estimate_tokens, skill_sections
from poneglyph.skills import BUNDLED_SKILLS, load_skill_catalog
from poneglyph.tool_export import EXPORT_FORMATS, export_tools

TOOL_NAMES = ["skill_find", "skill_open", "skill_search", "skill_list"]

INDEX_SKILL_MD = (
    "---\n"
    "name: index-fixture-skill\n"
    'description: "Fixture skill for the index tests."\n'
    "metadata:\n"
    '  version: "2.0.0"\n'
    '  tags: "index-fixture, testing"\n'
    '  requires: "code-reading, test-execution"\n'
    '  resources: "references/b.md, references/a.md"\n'
    "---\n\n"
    "# Index fixture\n\n"
    "## Knowledge\n\nText with Größe.\n\n"
    "```markdown\n## Not a section\n```\n\n"
    "### Sub heading\n\n"
    "## Method\n\n"
    "~~~~\n## Also not a section\n```\n~~~~\n\n"
    "## Boundaries\n"
)


def run_cli(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = cli.main(argv)
        except SystemExit as exit_:
            code = exit_.code
    return code, out.getvalue(), err.getvalue()


def mcp_tools_list():
    response = build_server().handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}})
    return response["result"]


class ToolsExportTests(unittest.TestCase):
    def setUp(self):
        self.reference = {tool.name: tool for tool in SkillToolset().tools()}

    def test_mcp_format_equals_server_tools_list(self):
        self.assertEqual(export_tools("mcp"), mcp_tools_list())

    def test_openai_shape(self):
        tools = export_tools("openai")
        self.assertEqual([tool["function"]["name"] for tool in tools], TOOL_NAMES)
        for tool in tools:
            self.assertEqual(set(tool), {"type", "function"})
            self.assertEqual(tool["type"], "function")
            function = tool["function"]
            self.assertEqual(set(function), {"name", "description", "parameters", "strict"})
            self.assertIs(function["strict"], False)
            reference = self.reference[function["name"]]
            self.assertEqual(function["description"], reference.description)
            self.assertEqual(function["parameters"], reference.input_schema)

    def test_anthropic_shape(self):
        tools = export_tools("anthropic")
        self.assertEqual([tool["name"] for tool in tools], TOOL_NAMES)
        for tool in tools:
            self.assertEqual(set(tool), {"name", "description", "input_schema"})
            reference = self.reference[tool["name"]]
            self.assertEqual(tool["description"], reference.description)
            self.assertEqual(tool["input_schema"], reference.input_schema)
            self.assertEqual(tool["input_schema"]["type"], "object")

    def test_openapi_is_documentation_only_3_1(self):
        document = export_tools("openapi")
        self.assertEqual(document["openapi"], "3.1.0")
        self.assertEqual(document["info"]["version"], __version__)
        self.assertIn("Documentation-only", document["info"]["description"])
        self.assertIn("does not ship an HTTP server", document["info"]["description"])
        self.assertNotIn("servers", document)
        self.assertEqual(list(document["paths"]), [f"/tools/{name}" for name in TOOL_NAMES])
        for name in TOOL_NAMES:
            operation = document["paths"][f"/tools/{name}"]["post"]
            self.assertEqual(operation["operationId"], name)
            schema = operation["requestBody"]["content"]["application/json"]["schema"]
            self.assertEqual(schema, self.reference[name].input_schema)
            self.assertIn("200", operation["responses"])

    def test_exports_do_not_alias_live_schemas(self):
        before = copy.deepcopy(mcp_tools_list())
        for fmt in EXPORT_FORMATS:
            exported = export_tools(fmt)
            text = json.dumps(exported)
            json.loads(text)
            if fmt == "openai":
                exported[0]["function"]["parameters"]["properties"].clear()
            elif fmt == "anthropic":
                exported[0]["input_schema"]["properties"].clear()
            elif fmt == "mcp":
                exported["tools"][0]["inputSchema"]["properties"].clear()
        self.assertEqual(mcp_tools_list(), before)

    def test_unknown_format_rejected(self):
        with self.assertRaises(ValueError):
            export_tools("yaml")
        code, out, err = run_cli(["tools", "export", "--format", "yaml"])
        self.assertEqual((code, out), (2, ""))
        self.assertIn("invalid choice", err)

    def test_cli_prints_each_format_as_json(self):
        for fmt in EXPORT_FORMATS:
            with self.subTest(fmt=fmt):
                code, out, err = run_cli(["tools", "export", "--format", fmt])
                self.assertEqual((code, err), (0, ""))
                self.assertEqual(json.loads(out), export_tools(fmt))


class SkillIndexTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "skills"
        directory = self.root / "index-fixture-skill" / "references"
        directory.mkdir(parents=True)
        (directory.parent / "SKILL.md").write_bytes(INDEX_SKILL_MD.encode("utf-8"))
        (directory / "a.md").write_bytes(b"alpha\n")
        (directory / "b.md").write_bytes("beta ✓\n".encode("utf-8"))
        self.service = SkillService(lambda: load_skill_catalog([self.root]))

    def test_fields_and_values(self):
        index = build_skill_index(self.service)
        self.assertEqual(index["schema_version"], INDEX_SCHEMA_VERSION)
        self.assertEqual(index["total"], 1)
        self.assertEqual(index["catalog_fingerprint"], self.service.list()["catalog_fingerprint"])
        skill = index["skills"][0]
        self.assertEqual(set(skill), {
            "id", "version", "fingerprint", "bytes", "est_tokens", "tags", "requires",
            "resources", "sections",
        })
        opened = self.service.open(id="index-fixture-skill")
        size = len(INDEX_SKILL_MD.encode("utf-8"))
        self.assertEqual(skill["id"], "index-fixture-skill")
        self.assertEqual(skill["version"], "2.0.0")
        self.assertEqual(skill["fingerprint"], opened["fingerprint"])
        self.assertEqual(skill["bytes"], size)
        self.assertEqual(skill["est_tokens"], (size + 3) // 4)
        self.assertEqual(skill["tags"], opened["tags"])
        self.assertEqual(skill["requires"], ["code-reading", "test-execution"])
        self.assertEqual(skill["resources"], [
            {"path": "references/a.md", "bytes": 6, "sha256": hashlib.sha256(b"alpha\n").hexdigest()},
            {"path": "references/b.md", "bytes": len("beta ✓\n".encode("utf-8")),
             "sha256": hashlib.sha256("beta ✓\n".encode("utf-8")).hexdigest()},
        ])
        self.assertEqual(skill["sections"], ["Knowledge", "Method", "Boundaries"])

    def test_estimate_tokens(self):
        self.assertEqual([estimate_tokens(n) for n in (0, 1, 4, 5, 8)], [0, 1, 1, 2, 2])

    def test_sections_ignore_frontmatter_and_fences(self):
        text = "---\nname: x\n## not\n---\n## A\n```\n## B\n```\n## C\n##D\n## \n"
        self.assertEqual(skill_sections(text), ["A", "C"])

    def test_cli_index_is_deterministic_and_read_only(self):
        before = sorted((p.relative_to(self.root), p.read_bytes()) for p in self.root.rglob("*") if p.is_file())
        first = run_cli(["skills", "index", "--json", "--root", str(self.root)])
        second = run_cli(["skills", "index", "--root", str(self.root)])
        self.assertEqual(first[0], 0, first[2])
        self.assertEqual(first, second)
        self.assertEqual(json.loads(first[1]), build_skill_index(self.service))
        after = sorted((p.relative_to(self.root), p.read_bytes()) for p in self.root.rglob("*") if p.is_file())
        self.assertEqual(before, after)

    def test_bundled_catalog_index(self):
        service = SkillService(lambda: load_skill_catalog([BUNDLED_SKILLS]))
        first = build_skill_index(service)
        self.assertEqual(json.dumps(first), json.dumps(build_skill_index(service)))
        ids = [skill["id"] for skill in first["skills"]]
        self.assertEqual(ids, sorted(ids))
        self.assertEqual(first["total"], service.list()["total"])
        for skill in first["skills"]:
            self.assertEqual(skill["est_tokens"], estimate_tokens(skill["bytes"]))
            paths = [item["path"] for item in skill["resources"]]
            self.assertEqual(paths, sorted(paths))

    def test_cli_index_error_exit_code(self):
        missing = str(self.root / "missing")
        index = run_cli(["skills", "index", "--root", missing])
        listing = run_cli(["skills", "list", "--root", missing])
        self.assertEqual(index[:2], (2, ""))
        self.assertTrue(index[2].startswith("error: "))
        self.assertEqual(index, listing)


class PrintConfigTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        env = {
            "HOME": str(self.home), "USERPROFILE": str(self.home),
            "APPDATA": str(self.home / "AppData" / "Roaming"),
            "LOCALAPPDATA": str(self.home / "AppData" / "Local"),
            "XDG_CONFIG_HOME": str(self.home / ".config"),
            "KIRO_HOME": str(self.home / ".kiro"), "GEMINI_HOME": str(self.home / ".gemini"),
            "CODEX_HOME": str(self.home / ".codex"), "CLAUDE_CONFIG_DIR": str(self.home / ".claude"),
            "OPENCODE_CONFIG_DIR": str(self.home / ".config" / "opencode"),
        }
        patcher = patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def forbid_side_effects(self):
        def fail(*args, **kwargs):
            raise AssertionError("print-config must not write or spawn")
        for target in (
            patch.object(setup_config, "_atomic_write", fail),
            patch.object(setup_config, "_run_client_process", fail),
            patch.object(setup_config, "verify_server", fail),
            patch.object(setup_config, "run_setup", fail),
            patch.object(subprocess, "Popen", fail),
            patch.object(subprocess, "run", fail),
        ):
            target.start()
            self.addCleanup(target.stop)

    def snapshot(self):
        return sorted(str(p.relative_to(self.home)) for p in self.home.rglob("*"))

    def test_writes_nothing_for_every_client(self):
        self.forbid_side_effects()
        before = self.snapshot()
        for client in ("all", *PRINT_CONFIG_CLIENTS):
            with self.subTest(client=client):
                code, out, err = run_cli(["setup", "--print-config", client])
                self.assertEqual((code, err), (0, ""))
                json.loads(out)
        code, out, err = run_cli(["setup", "--print-config"])
        self.assertEqual(code, 0)
        self.assertEqual([c["client"] for c in json.loads(out)["clients"]], list(PRINT_CONFIG_CLIENTS))
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(before, [])

    def test_shapes_match_setup_registrations(self):
        spec = setup_config.build_launch_spec()
        launch = [spec.command, *spec.args]
        payload = print_config_payload("all", spec)
        self.assertEqual(payload["launch"], {"command": spec.command, "args": list(spec.args)})
        self.assertIn("nothing was written", payload["note"])
        entries = {entry["client"]: entry for entry in payload["clients"]}
        self.assertEqual(list(entries), list(PRINT_CONFIG_CLIENTS))
        for name in ("generic", "kiro", "agy"):
            self.assertEqual(entries[name]["config"], {"mcpServers": {"poneglyph": spec.registration()}})
        self.assertEqual(entries["generic"]["command"], launch)
        self.assertEqual(entries["opencode"]["config"]["mcp"]["poneglyph"],
                         setup_config._opencode_registration(spec))
        self.assertEqual(entries["claude"]["command"],
                         ["claude", "mcp", "add", "--scope", "user", "poneglyph", "--", *launch])
        self.assertEqual(entries["codex"]["command"], ["codex", "mcp", "add", "poneglyph", "--", *launch])
        self.assertEqual(spec.args[0], "-I")
        self.assertTrue(Path(spec.args[1]).is_absolute())
        for entry in entries.values():
            self.assertEqual(entry["transport"], "stdio")

    def test_cannot_combine_with_real_setup_options(self):
        self.forbid_side_effects()
        for argv in (["setup", "--print-config", "kiro", "--dry-run"],
                     ["setup", "--print-config", "--client", "kiro"],
                     ["setup", "--print-config", "nonsense"]):
            with self.subTest(argv=argv):
                code, out, err = run_cli(argv)
                self.assertEqual((code, out), (2, ""))
        self.assertEqual(self.snapshot(), [])

    def test_unknown_client_rejected(self):
        with self.assertRaises(ValueError):
            print_config_payload("vscode")


if __name__ == "__main__":
    unittest.main()
