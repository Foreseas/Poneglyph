"""The index CLI: search, list, open, categories, update, sources."""

from __future__ import annotations

import io
import json
import os
import sys
import unittest
import unittest.mock
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from index_helpers import IndexTestCase  # noqa: E402
from poneglyph.cli import main  # noqa: E402


class CliTests(IndexTestCase):
    def run_cli(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_search_text_and_json(self):
        code, out, _ = self.run_cli("search", "routine-cheap-gate-and-backoff")
        self.assertEqual(code, 0)
        self.assertIn(" 1. workflows/routine-cheap-gate-and-backoff  [workflows · skill · score", out)
        self.assertIn("Read one with: poneglyph open workflows/routine-cheap-gate-and-backoff", out)
        code, out, _ = self.run_cli("search", "backoff", "jitter", "--json", "--in", "library")
        payload = json.loads(out)
        self.assertEqual(payload["query"], "backoff jitter")
        self.assertEqual([r["key"] for r in payload["results"]], ["library/design-backoff-and-timeouts"])
        self.assertNotIn("body", payload["results"][0])

    def test_search_no_hit_and_bad_query(self):
        code, out, _ = self.run_cli("search", "xylophonequark")
        self.assertEqual((code, out.splitlines()[0]),
                         (0, 'No matching skill found for "xylophonequark" (3 entries indexed).'))
        payload = json.loads(self.run_cli("search", "xylophonequark", "--json")[1])
        self.assertEqual((payload["results"], payload["message"]), ([], "No matching skill found"))
        code, _, err = self.run_cli("search", "!!!")
        self.assertEqual((code, err.strip()), (2, "error: query must contain a word or number"))
        self.assertEqual(self.run_cli("search", "x", "--limit", "0")[0], 2)

    def test_unknown_category_or_source_is_reported_on_stderr(self):
        for command in ("search", "list"):
            extra = ("routine",) if command == "search" else ()
            code, out, err = self.run_cli(command, *extra, "--category", "no-such-category")
            self.assertEqual(code, 0)
            self.assertIn("no entry has the category or tag 'no-such-category'", err)
            self.assertIn("poneglyph categories", err)
            code, out, err = self.run_cli(command, *extra, "--in", "no-such-source", "--json")
            self.assertEqual(code, 0)
            self.assertIn("no source named 'no-such-source'", err)
            json.loads(out)  # stdout stays valid JSON
        code, _, err = self.run_cli("search", "routine", "--category", "workflow")
        self.assertEqual((code, err), (0, ""))

    def test_open_header_raw_json_and_missing(self):
        code, out, _ = self.run_cli("open", "wardrobe")
        self.assertEqual(code, 0)
        first, blank, *rest = out.splitlines()
        self.assertTrue(first.startswith("[poneglyph] handbooks/wardrobe · guide · handbook · "))
        self.assertEqual(blank, "")
        self.assertEqual(rest[0], "# Wardrobe guide")
        code, out, _ = self.run_cli("open", "wardrobe", "--raw")
        # --raw into a pipe prints the file exactly (no header, no added or removed newline)
        self.assertEqual(out, (self.guides / "wardrobe.md").read_text(encoding="utf-8"))
        code, out, _ = self.run_cli("open", "workflows/routine-cheap-gate-and-backoff", "--json")
        self.assertEqual(json.loads(out)["id"], "routine-cheap-gate-and-backoff")
        code, _, err = self.run_cli("open", "routine-cheap")
        self.assertEqual(code, 2)
        self.assertIn("did you mean: routine-cheap-gate-and-backoff", err)

    def test_open_prints_a_skill_without_its_metadata(self):
        """Name, tags and review notes are for the search; the reader has already chosen the skill."""
        path = self.library / "design-backoff-and-timeouts" / "SKILL.md"
        code, out, _ = self.run_cli("open", "design-backoff-and-timeouts")
        self.assertEqual(code, 0)
        first, blank, rest = out.split("\n", 2)
        self.assertTrue(first.startswith("[poneglyph] library/design-backoff-and-timeouts · skill · "))
        self.assertEqual((blank, rest), ("", "# Backoff\n\nRetry budget, jitter, deadlines.\n"))
        self.assertEqual(self.run_cli("open", "design-backoff-and-timeouts", "--raw")[1], path.read_text(encoding="utf-8"))
        full = json.loads(self.run_cli("open", "design-backoff-and-timeouts", "--json")[1])
        self.assertEqual(full["content"], path.read_text(encoding="utf-8"))

    def test_open_says_what_a_comparison_left_out(self):
        path = self.library / "design-backoff-and-timeouts" / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        checked = '  status: "verified"\n  sources-checked: "2026-12-23"\n  not-checked: "the examples were not run"\n'
        self.write(path, text.replace('  version: "1.0.0"\n', checked))
        lines = self.run_cli("open", "design-backoff-and-timeouts")[1].splitlines()
        self.assertEqual(lines[1:4], ["[poneglyph] checked against sources on 2026-12-23; not covered: the examples were not run",
                                      "", "# Backoff"])
        self.write(path, text.replace('  version: "1.0.0"\n', '  status: "unverified"\n  not-checked: "all of it"\n'))
        self.assertEqual(self.run_cli("open", "design-backoff-and-timeouts")[1].splitlines()[1:3], ["", "# Backoff"])

    def test_open_prints_a_note_as_it_is_and_never_nothing(self):
        note = "---\ntitle: Trip\nstatus: booked\n---\n\nTake the early train.\n"
        self.write(self.guides / "trip.md", note)
        self.assertTrue(self.run_cli("open", "handbooks/trip")[1].endswith("\n\n" + note))
        empty = "---\nname: only-a-header\ndescription: Nothing below.\n---\n"
        self.write(self.library / "only-a-header" / "SKILL.md", empty)
        self.assertTrue(self.run_cli("open", "library/only-a-header")[1].endswith("\n\n" + empty))

    def test_list_and_categories(self):
        code, out, _ = self.run_cli("list")
        self.assertEqual((code, out.splitlines()[-1]), (0, "3 entries"))
        code, out, _ = self.run_cli("list", "--category", "workflow", "--json")
        self.assertEqual([e["id"] for e in json.loads(out)["entries"]], ["routine-cheap-gate-and-backoff"])
        code, out, _ = self.run_cli("categories")
        self.assertIn("workflow", out)
        self.assertTrue(out.splitlines()[-1].startswith("3 categories, 3 entries"))
        code, out, _ = self.run_cli("categories", "--tags", "--json")
        self.assertIn({"tag": "retries", "entries": 1}, json.loads(out))

    def test_sources_add_update_find_remove(self):
        drop = self.tmp / "drop"
        self.write(drop / "smoke-skill" / "SKILL.md",
                   "---\nname: smoke-skill\ndescription: Smoke test wombat skill\n---\n# Smoke\n")
        code, out, _ = self.run_cli("sources", "add", str(drop), "--name", "drop", "--category", "smoke")
        self.assertEqual(code, 0)
        code, out, _ = self.run_cli("update")
        self.assertEqual(code, 0)
        self.assertIn("+ drop/smoke-skill", out)
        self.assertIn("index: 4 entries", out)
        self.assertIn("note: missing: directory not found", out)
        self.assertIn(f"drop                  1 entries  {drop}", out)
        self.write_config([{"name": "pkg", "path": "{package}/no-such-dir", "kind": "guide"}])
        self.assertIn(f"poneglyph{os.sep}no-such-dir", self.run_cli("update")[1])
        self.write_config([{"name": "workflows", "path": str(self.workflows), "kind": "skill"}])
        self.assertEqual(json.loads(self.run_cli("search", "wombat", "--json")[1])["results"][0]["key"],
                         "drop/smoke-skill")
        code, out, _ = self.run_cli("sources")
        self.assertIn("drop", out)
        self.assertEqual(self.run_cli("sources", "remove", "drop")[0], 0)
        code, out, _ = self.run_cli("update", "--json")
        self.assertEqual(json.loads(out)["changes"]["removed"], ["drop/smoke-skill"])
        code, out, _ = self.run_cli("search", "wombat")
        self.assertEqual(code, 0)
        self.assertIn("No matching skill found", out)
        code, _, err = self.run_cli("sources", "remove", "drop")
        self.assertEqual((code, err.strip()), (2, "error: no local source named drop"))

    def test_one_off_source_flag(self):
        extra = self.tmp / "oneoff"
        self.write(extra / "note.md", "# Note\n\nOcelot facts.")
        code, out, _ = self.run_cli("search", "ocelot", "--source", str(extra))
        self.assertEqual(code, 0)
        self.assertIn("note  [extra-oneoff", out)
        code, out, _ = self.run_cli("search", "ocelot")
        self.assertEqual(code, 0)
        self.assertIn("No matching skill found", out)

    def test_update_pull_without_git_is_reported_not_fatal(self):
        from unittest.mock import patch
        with patch("poneglyph.cli._git_pull", return_value=(False, "no upstream branch configured; pull skipped")):
            code, out, _ = self.run_cli("update", "--pull")
        self.assertEqual(code, 0)
        self.assertIn("pull: no upstream branch configured; pull skipped", out)
        with patch("poneglyph.cli._git_pull", return_value=(False, "fatal: diverged")):
            code, _, err = self.run_cli("update", "--pull")
        self.assertEqual((code, err.strip()), (2, "error: git pull failed: fatal: diverged"))

    def test_update_pull_failure_json_on_stdout(self):
        from unittest.mock import patch

        with patch("poneglyph.cli._git_pull", return_value=(False, "fatal: diverged")):
            code, out, err = self.run_cli("update", "--pull", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(err, "")
        payload = json.loads(out)
        self.assertEqual(set(payload), {"error"})
        self.assertEqual(payload["error"], "git pull failed: fatal: diverged")

    def test_validate_strict_library(self):
        root = self.tmp / "strict"
        self.write(root / "good-skill" / "SKILL.md",
                   '---\nname: good-skill\ndescription: "ok"\nmetadata:\n  version: "1.0.0"\n---\nbody\n')
        code, out, _ = self.run_cli("validate", "--root", str(root))
        self.assertEqual((code, json.loads(out)["skills"]), (0, 1))
        self.write(root / "bad_skill" / "SKILL.md", "---\nname: bad_skill\n---\n")
        code, _, err = self.run_cli("validate", "--root", str(root))
        self.assertEqual(code, 2)
        self.assertIn("1 problem found; 1 valid skill", err)

    def test_tools_export(self):
        code, out, _ = self.run_cli("tools", "export", "--format", "mcp")
        self.assertEqual([t["name"] for t in json.loads(out)["tools"]], ["skill_find", "skill_open", "skill_search", "skill_list"])


    def test_sources_list_json_emits_json_error_on_bad_config(self):
        cfg_dir = self.tmp / "bad-cfg"
        cfg_dir.mkdir()
        (cfg_dir / "sources.json").write_text("{not valid json", encoding="utf-8")
        with unittest.mock.patch.dict(os.environ, {"PONEGLYPH_CONFIG_DIR": str(cfg_dir)}):
            code, out, err = self.run_cli("sources", "--json")
        self.assertEqual(code, 2)
        self.assertEqual(err, "")
        self.assertIn("error", json.loads(out))

    def test_lock_json_emits_json_error_on_oserror(self):
        target_dir = self.tmp / "a-directory"
        target_dir.mkdir()
        code, out, err = self.run_cli("lock", "--json", "--out", str(target_dir))
        self.assertEqual(code, 2)
        self.assertEqual(err, "")
        self.assertIn("error", json.loads(out))

    def test_lint_json_emits_json_error_on_oserror(self):
        from poneglyph import lint
        with unittest.mock.patch.object(lint, "lint_paths", side_effect=PermissionError("denied")):
            code, out, err = self.run_cli("lint", "--json", str(self.tmp))
        self.assertEqual(code, 2)
        self.assertEqual(err, "")
        self.assertEqual(json.loads(out), {"error": "denied"})


    def test_list_tag_filter_sort_limit_and_count(self):
        # Single tag filter (case-insensitive)
        code, out, err = self.run_cli("list", "--tag", "RETRIES", "--json")
        self.assertEqual((code, err), (0, ""))
        data = json.loads(out)
        self.assertEqual(data["total"], 1)
        self.assertEqual([e["id"] for e in data["entries"]], ["design-backoff-and-timeouts"])

        # Repeatable --tag requires all requested tags
        code, out, _ = self.run_cli("list", "--tag", "retries", "--tag", "resilience", "--json")
        self.assertEqual(code, 0)
        self.assertEqual([e["id"] for e in json.loads(out)["entries"]], ["design-backoff-and-timeouts"])
        code, out, _ = self.run_cli("list", "--tag", "retries", "--tag", "missing-tag", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["entries"], [])

        # Unknown tag reports a helpful note on stderr
        code, out, err = self.run_cli("list", "--tag", "no-such-tag")
        self.assertEqual(code, 0)
        self.assertIn("no entry has the tag 'no-such-tag'", err)
        self.assertIn("poneglyph categories --tags", err)

        # Sorting by key, title, source, kind
        for field in ("key", "title", "source", "kind"):
            code, out, err = self.run_cli("list", "--sort", field, "--json")
            self.assertEqual((code, err), (0, ""))
            entries = json.loads(out)["entries"]
            self.assertEqual(len(entries), 3)
            if field == "title":
                titles = [e["title"].casefold() for e in entries]
                self.assertEqual(titles, sorted(titles))
            elif field == "kind":
                kinds = [e["kind"].casefold() for e in entries]
                self.assertEqual(kinds, sorted(kinds))
            elif field == "source":
                sources = [e["source"].casefold() for e in entries]
                self.assertEqual(sources, sorted(sources))
            elif field == "key":
                keys = [e["key"].casefold() for e in entries]
                self.assertEqual(keys, sorted(keys))

        # --limit truncates output and keeps total accurate
        code, out, _ = self.run_cli("list", "--limit", "2")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines()[-1], "showing 2 of 3 entries")
        self.assertEqual(len(out.splitlines()), 3)

        code, out, _ = self.run_cli("list", "--limit", "2", "--json")
        self.assertEqual(code, 0)
        limited = json.loads(out)
        self.assertEqual(limited["total"], 3)
        self.assertEqual(len(limited["entries"]), 2)

        # Invalid/negative --limit rejected cleanly in text and JSON
        for bad in ("0", "-1", "-5"):
            code, _, err = self.run_cli("list", "--limit", bad)
            self.assertEqual(code, 2)
            self.assertIn("--limit must be a positive integer", err)
            code, out, err = self.run_cli("list", "--limit", bad, "--json")
            self.assertEqual((code, err), (2, ""))
            self.assertIn("--limit must be a positive integer", json.loads(out)["error"])

        # --count in text and JSON
        code, out, _ = self.run_cli("list", "--count")
        self.assertEqual((code, out.strip()), (0, "3"))
        code, out, _ = self.run_cli("list", "--tag", "retries", "--count", "--json")
        self.assertEqual((code, json.loads(out)), (0, {"count": 1}))

    def test_search_tag_filter_text_json_and_explain(self):
        # Case-insensitive single tag filter
        code, out, err = self.run_cli("search", "backoff", "--tag", "RETRIES", "--json")
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        self.assertEqual([r["key"] for r in payload["results"]], ["library/design-backoff-and-timeouts"])

        # Text mode with --tag
        code, out, err = self.run_cli("search", "backoff", "--tag", "retries")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("library/design-backoff-and-timeouts", out)
        self.assertNotIn("workflows/routine-cheap-gate-and-backoff", out)

        # Repeatable --tag requires all tags (AND semantics)
        code, out, err = self.run_cli("search", "backoff", "--tag", "retries", "--tag", "resilience", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual([r["key"] for r in json.loads(out)["results"]], ["library/design-backoff-and-timeouts"])

        code, out, err = self.run_cli("search", "backoff", "--tag", "retries", "--tag", "missing-tag", "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["results"], [])
        self.assertIn("no entry has the tag 'missing-tag'", err)

        # --tag combined with --explain scopes explanation candidates to the tag
        code, out, err = self.run_cli("search", "backoff", "--tag", "retries", "--explain", "--json")
        self.assertEqual((code, err), (0, ""))
        explained = json.loads(out)["explanation"]
        self.assertEqual([c["key"] for c in explained["top_candidates"]], ["library/design-backoff-and-timeouts"])

        code, out, err = self.run_cli("search", "backoff", "--tag", "retries", "--explain")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("Explanation (", out)
        self.assertIn("library/design-backoff-and-timeouts", out)

    def test_open_metadata_text_json_and_errors(self):
        # Text mode prints structured metadata without the markdown body
        code, out, err = self.run_cli("open", "library/design-backoff-and-timeouts", "--metadata")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("key:", out)
        self.assertIn("library/design-backoff-and-timeouts", out)
        self.assertIn("title:", out)
        self.assertIn("source:", out)
        self.assertIn("tags:", out)
        self.assertIn("retries, timeouts, resilience", out)
        self.assertIn("path:", out)
        self.assertNotIn("Add jitter", out)

        # JSON mode includes metadata fields and omits body/content
        code, out, err = self.run_cli("open", "library/design-backoff-and-timeouts", "--metadata", "--json")
        self.assertEqual((code, err), (0, ""))
        meta = json.loads(out)
        self.assertEqual(meta["key"], "library/design-backoff-and-timeouts")
        self.assertEqual(meta["source"], "library")
        self.assertEqual(meta["kind"], "skill")
        self.assertEqual(meta["tags"], ["retries", "timeouts", "resilience"])
        self.assertIn("sha256", meta)
        self.assertIn("bytes", meta)
        self.assertNotIn("content", meta)
        self.assertNotIn("body", meta)

        # Combining --metadata and --raw is rejected cleanly
        code, _, err = self.run_cli("open", "wardrobe", "--metadata", "--raw")
        self.assertEqual(code, 2)
        self.assertIn("--metadata cannot be combined with --raw", err)
        code, out, err = self.run_cli("open", "wardrobe", "--metadata", "--raw", "--json")
        self.assertEqual((code, err), (2, ""))
        self.assertIn("--metadata cannot be combined with --raw", json.loads(out)["error"])

        # Missing entry fails cleanly with --metadata
        code, _, err = self.run_cli("open", "no-such-entry", "--metadata")
        self.assertEqual(code, 2)
        self.assertIn("no entry named", err)


    def test_search_and_list_keys_only_and_invalid_combinations(self):
        # search --keys-only outputs one <source>/<id> per line
        code, out, err = self.run_cli("search", "backoff", "jitter", "--keys-only")
        self.assertEqual((code, err), (0, ""))
        lines = [line for line in out.splitlines() if line.strip()]
        self.assertGreaterEqual(len(lines), 1)
        self.assertEqual(lines[0], "library/design-backoff-and-timeouts")
        self.assertNotIn("Read one with:", out)

        # search --keys-only with no match prints nothing and exits 0
        code, out, err = self.run_cli("search", "xyznonexistentterm999", "--keys-only")
        self.assertEqual((code, out, err), (0, "", ""))

        # list --keys-only respects --sort and --limit
        code, out, err = self.run_cli("list", "--sort", "title", "--limit", "2", "--keys-only")
        self.assertEqual((code, err), (0, ""))
        lines = [line for line in out.splitlines() if line.strip()]
        self.assertEqual(len(lines), 2)
        for line in lines:
            self.assertIn("/", line)
        self.assertNotIn("entries", out)

        # Incompatible combinations exit 2 cleanly
        for argv, msg in (
            (["search", "backoff", "--keys-only", "--json"], "--keys-only cannot be combined with --json"),
            (["search", "backoff", "--keys-only", "--explain"], "--keys-only cannot be combined with --explain"),
            (["list", "--keys-only", "--json"], "--keys-only cannot be combined with --json"),
            (["list", "--keys-only", "--count"], "--keys-only cannot be combined with --count"),
        ):
            code, out, err = self.run_cli(*argv)
            self.assertEqual(code, 2)
            if "--json" in argv:
                self.assertEqual(err, "")
                self.assertIn(msg, json.loads(out)["error"])
            else:
                self.assertIn(msg, err)

    def test_categories_min_entries_and_limit(self):
        # Categories with --min-entries and --limit in JSON and text
        code, all_out, err = self.run_cli("categories", "--json")
        self.assertEqual((code, err), (0, ""))
        all_cats = json.loads(all_out)
        self.assertGreaterEqual(len(all_cats), 2)

        code, lim_out, err = self.run_cli("categories", "--limit", "1", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(len(json.loads(lim_out)), 1)

        code, min_out, err = self.run_cli("categories", "--min-entries", "2", "--json")
        self.assertEqual((code, err), (0, ""))
        filtered = json.loads(min_out)
        self.assertTrue(all(item["entries"] >= 2 for item in filtered))

        code, text_out, err = self.run_cli("categories", "--min-entries", "2", "--limit", "1")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("categories,", text_out)

        # --tags also supports --min-entries and --limit
        code, tag_out, err = self.run_cli("categories", "--tags", "--min-entries", "1", "--limit", "2", "--json")
        self.assertEqual((code, err), (0, ""))
        tags_payload = json.loads(tag_out)
        self.assertLessEqual(len(tags_payload), 2)
        self.assertTrue(all(item["entries"] >= 1 for item in tags_payload))

        # Invalid values (< 1) rejected with exit 2 in text & JSON
        for flag, msg in (
            ("--min-entries", "--min-entries must be a positive integer"),
            ("--limit", "--limit must be a positive integer"),
        ):
            for bad in ("0", "-3"):
                code, _, err = self.run_cli("categories", flag, bad)
                self.assertEqual(code, 2)
                self.assertIn(msg, err)
                code, out, err = self.run_cli("categories", flag, bad, "--json")
                self.assertEqual((code, err), (2, ""))
                self.assertIn(msg, json.loads(out)["error"])


    def test_search_and_list_offset_pagination(self):
        # Full list baseline
        code, all_raw, err = self.run_cli("list", "--sort", "key", "--json")
        self.assertEqual((code, err), (0, ""))
        all_payload = json.loads(all_raw)
        all_keys = [e["key"] for e in all_payload["entries"]]
        self.assertGreaterEqual(len(all_keys), 3)
        self.assertEqual(all_payload["total"], len(all_keys))
        self.assertEqual(all_payload["offset"], 0)
        self.assertIsNone(all_payload["limit"])

        # list --offset + --limit in JSON, text, --keys-only, and --count
        code, page_raw, err = self.run_cli("list", "--sort", "key", "--offset", "1", "--limit", "2", "--json")
        self.assertEqual((code, err), (0, ""))
        page = json.loads(page_raw)
        self.assertEqual(page["total"], len(all_keys))
        self.assertEqual(page["limit"], 2)
        self.assertEqual(page["offset"], 1)
        self.assertEqual([e["key"] for e in page["entries"]], all_keys[1:3])

        code, keys_out, err = self.run_cli("list", "--sort", "key", "--offset", "1", "--limit", "2", "--keys-only")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(keys_out.splitlines(), all_keys[1:3])

        code, text_out, err = self.run_cli("list", "--sort", "key", "--offset", "1", "--limit", "1")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"showing 2-2 of {len(all_keys)} entries", text_out)

        # list --offset past end -> empty page, exit 0
        code, past_raw, err = self.run_cli("list", "--offset", "999", "--json")
        self.assertEqual((code, err), (0, ""))
        past = json.loads(past_raw)
        self.assertEqual(past["entries"], [])
        self.assertEqual(past["total"], len(all_keys))
        self.assertEqual(past["offset"], 999)

        # list --count with --offset still reports total count cleanly
        code, cnt_out, err = self.run_cli("list", "--offset", "1", "--count")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(cnt_out.strip(), str(len(all_keys)))

        # search --offset + --limit in JSON, text, and --keys-only
        code, s_all_raw, err = self.run_cli("search", "backoff", "--json")
        self.assertEqual((code, err), (0, ""))
        s_all = json.loads(s_all_raw)
        s_keys = [r["key"] for r in s_all["results"]]
        self.assertGreaterEqual(len(s_keys), 2)
        self.assertEqual(s_all["total"], len(s_keys))
        self.assertEqual(s_all["limit"], 10)
        self.assertEqual(s_all["offset"], 0)

        code, s_page_raw, err = self.run_cli("search", "backoff", "--offset", "1", "--limit", "1", "--json")
        self.assertEqual((code, err), (0, ""))
        s_page = json.loads(s_page_raw)
        self.assertEqual(s_page["total"], len(s_keys))
        self.assertEqual(s_page["limit"], 1)
        self.assertEqual(s_page["offset"], 1)
        self.assertEqual([r["key"] for r in s_page["results"]], s_keys[1:2])

        code, s_keys_out, err = self.run_cli("search", "backoff", "--offset", "1", "--limit", "1", "--keys-only")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(s_keys_out.splitlines(), s_keys[1:2])

        code, s_text_out, err = self.run_cli("search", "backoff", "--offset", "1", "--limit", "1")
        self.assertEqual((code, err), (0, ""))
        self.assertIn(f"showing 2-2 of {len(s_keys)} results", s_text_out)

        # search --offset past end -> empty results, no false NO_MATCH_MESSAGE
        code, s_past_raw, err = self.run_cli("search", "backoff", "--offset", "99", "--json")
        self.assertEqual((code, err), (0, ""))
        s_past = json.loads(s_past_raw)
        self.assertEqual(s_past["results"], [])
        self.assertEqual(s_past["total"], len(s_keys))
        self.assertNotIn("message", s_past)

        # Negative --offset rejected with exit 2 in text and JSON
        for cmd in (["search", "backoff", "--offset", "-1"], ["list", "--offset", "-2"]):
            code, _, err = self.run_cli(*cmd)
            self.assertEqual(code, 2)
            self.assertIn("--offset must be a non-negative integer", err)
            code, out, err = self.run_cli(*cmd, "--json")
            self.assertEqual((code, err), (2, ""))
            self.assertIn("--offset must be a non-negative integer", json.loads(out)["error"])

    def test_categories_tags_text_and_empty_min_entries(self):
        code, text_out, err = self.run_cli("categories", "--tags", "--min-entries", "1", "--limit", "2")
        self.assertEqual((code, err), (0, ""))
        lines = [line for line in text_out.splitlines() if line.strip()]
        self.assertGreaterEqual(len(lines), 1)
        self.assertLessEqual(len(lines), 2)

        code, empty_raw, err = self.run_cli("categories", "--tags", "--min-entries", "999", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(empty_raw), [])


    def test_open_toc_and_section_text_json_and_errors(self):
        # Create a note with frontmatter, nested headings, and fenced code blocks containing # lines
        note_path = self.guides / "toc-demo.md"
        note_path.write_text(
            "---\n"
            "title: TOC Demo\n"
            "# frontmatter comment\n"
            "---\n"
            "# Main Title\n"
            "Intro text.\n"
            "\n"
            "## Setup Guide ##\n"
            "Run this first:\n"
            "```bash\n"
            "# Not a heading\n"
            "## Also not a heading\n"
            "```\n"
            "### Details\n"
            "Deep setup details.\n"
            "~~~python\n"
            "# Tilde fence comment\n"
            "~~~\n"
            "## Troubleshooting\n"
            "Check logs.\n",
            encoding="utf-8",
        )
        code, _, err = self.run_cli("update")
        self.assertEqual((code, err), (0, ""))

        # --toc in JSON ignores frontmatter and fenced code blocks, strips closing hashes
        code, toc_raw, err = self.run_cli("open", "handbooks/toc-demo", "--toc", "--json")
        self.assertEqual((code, err), (0, ""))
        toc_data = json.loads(toc_raw)
        self.assertEqual(toc_data["key"], "handbooks/toc-demo")
        self.assertNotIn("content", toc_data)
        self.assertEqual(
            [(h["level"], h["title"]) for h in toc_data["headings"]],
            [
                (1, "Main Title"),
                (2, "Setup Guide"),
                (3, "Details"),
                (2, "Troubleshooting"),
            ],
        )
        self.assertEqual([h["line"] for h in toc_data["headings"]], [5, 8, 14, 19])

        # --toc in text renders indented headings
        code, toc_text, err = self.run_cli("open", "handbooks/toc-demo", "--toc")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("[poneglyph] handbooks/toc-demo · 4 headings", toc_text)
        self.assertIn("  ## Setup Guide", toc_text)
        self.assertIn("    ### Details", toc_text)
        self.assertNotIn("Not a heading", toc_text)
        self.assertNotIn("Tilde fence comment", toc_text)

        # --section exact case-insensitive match includes subsections up to next equal/higher heading
        code, sec_raw, err = self.run_cli("open", "handbooks/toc-demo", "--section", "setup guide", "--json")
        self.assertEqual((code, err), (0, ""))
        sec_data = json.loads(sec_raw)
        self.assertEqual(sec_data["section"], {"level": 2, "title": "Setup Guide", "line": 8})
        self.assertIn("## Setup Guide ##", sec_data["content"])
        self.assertIn("### Details", sec_data["content"])
        self.assertIn("Deep setup details.", sec_data["content"])
        self.assertNotIn("## Troubleshooting", sec_data["content"])

        # --section substring match + text & --raw
        code, sec_text, err = self.run_cli("open", "handbooks/toc-demo", "--section", "trouble")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("[poneglyph] handbooks/toc-demo · section: Troubleshooting", sec_text)
        self.assertIn("Check logs.", sec_text)

        code, sec_only, err = self.run_cli("open", "handbooks/toc-demo", "--section", "trouble", "--raw")
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("[poneglyph]", sec_only)
        self.assertEqual(sec_only.strip(), "## Troubleshooting\nCheck logs.")

        # --section not found exits 1 cleanly in text and JSON with available_sections
        code, out, err = self.run_cli("open", "handbooks/toc-demo", "--section", "Nonexistent Heading")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("section not found", err)
        self.assertIn("available sections: Main Title, Setup Guide, Details, Troubleshooting", err)

        code, out, err = self.run_cli("open", "handbooks/toc-demo", "--section", "Nonexistent Heading", "--json")
        self.assertEqual((code, err), (1, ""))
        missing = json.loads(out)
        self.assertIn("section not found", missing["error"])
        self.assertEqual(missing["key"], "handbooks/toc-demo")
        self.assertEqual(missing["headings"], ["Main Title", "Setup Guide", "Details", "Troubleshooting"])
        self.assertEqual(missing["available_sections"], ["Main Title", "Setup Guide", "Details", "Troubleshooting"])
        self.assertEqual(missing["suggested_sections"], [])

        # --section typo surfaces fuzzy suggested_sections in stderr and JSON
        code, out, err = self.run_cli("open", "handbooks/toc-demo", "--section", "Setp Guide")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("did you mean: Setup Guide", err)
        self.assertIn("available sections: Main Title, Setup Guide, Details, Troubleshooting", err)

        code, out, err = self.run_cli("open", "handbooks/toc-demo", "--section", "Setp Guide", "--json")
        self.assertEqual((code, err), (1, ""))
        typo_missing = json.loads(out)
        self.assertEqual(typo_missing["suggested_sections"], ["Setup Guide"])
        self.assertEqual(typo_missing["available_sections"], ["Main Title", "Setup Guide", "Details", "Troubleshooting"])

        # --section not found on an entry without headings omits text hint and returns [] in JSON
        self.write(self.guides / "no-headings.md", "Plain body text without markdown headings.\n")
        code, out, err = self.run_cli("open", "handbooks/no-headings", "--section", "Anything")
        self.assertEqual(code, 1)
        self.assertEqual(out, "")
        self.assertIn("section not found", err)
        self.assertNotIn("available sections:", err)

        code, out, err = self.run_cli("open", "handbooks/no-headings", "--section", "Anything", "--json")
        self.assertEqual((code, err), (1, ""))
        missing_empty = json.loads(out)
        self.assertEqual(missing_empty["key"], "handbooks/no-headings")
        self.assertEqual(missing_empty["available_sections"], [])
        self.assertEqual(missing_empty["suggested_sections"], [])

        # Incompatible combinations exit 2 cleanly in text and JSON
        for argv, msg in (
            (["open", "handbooks/toc-demo", "--toc", "--metadata"], "--toc cannot be combined with --metadata"),
            (["open", "handbooks/toc-demo", "--toc", "--raw"], "--toc cannot be combined with --raw"),
            (["open", "handbooks/toc-demo", "--toc", "--section", "Setup"], "--toc cannot be combined with --section"),
            (["open", "handbooks/toc-demo", "--section", "Setup", "--metadata"], "--section cannot be combined with --metadata"),
            (["open", "handbooks/toc-demo", "--section", "   "], "--section must not be empty"),
        ):
            code, _, err = self.run_cli(*argv)
            self.assertEqual(code, 2)
            self.assertIn(msg, err)
            code, out, err = self.run_cli(*argv, "--json")
            self.assertEqual((code, err), (2, ""))
            self.assertIn(msg, json.loads(out)["error"])


    def test_update_check_missing_corrupt_fresh_and_drift_read_only(self):
        from poneglyph.index import check_index, index_path

        # 1. Missing stored index -> exit 1, status=missing, no file written
        self.assertFalse(index_path().exists())
        code, out, err = self.run_cli("update", "--check", "--json")
        self.assertEqual((code, err), (1, ""))
        payload = json.loads(out)
        self.assertEqual(payload["status"], "missing")
        self.assertIs(payload["up_to_date"], False)
        self.assertIs(payload["written"], False)
        self.assertEqual(payload["stored_entries"], 0)
        self.assertGreater(payload["counts"]["added"], 0)
        self.assertEqual(payload["counts"]["modified"], 0)
        self.assertEqual(payload["counts"]["removed"], 0)
        self.assertFalse(index_path().exists())

        # Text output for missing index
        code, out, err = self.run_cli("update", "--check")
        self.assertEqual((code, err), (1, ""))
        self.assertIn("index: missing", out)
        self.assertFalse(index_path().exists())

        # 2. Corrupt stored index -> exit 1, status=corrupt, file untouched
        index_path().parent.mkdir(parents=True, exist_ok=True)
        index_path().write_text("{not valid json", encoding="utf-8")
        corrupt_before = index_path().read_bytes()
        code, out, err = self.run_cli("update", "--check", "--json")
        self.assertEqual((code, err), (1, ""))
        payload = json.loads(out)
        self.assertEqual(payload["status"], "corrupt")
        self.assertIs(payload["up_to_date"], False)
        self.assertEqual(index_path().read_bytes(), corrupt_before)

        # 3. Build index normally, then --check -> exit 0, up_to_date=True, file untouched
        self.write(self.guides / "temp-remove.md", "# Temp Remove\n\nWill be removed.\n")
        code, _, _ = self.run_cli("update")
        self.assertEqual(code, 0)
        stored_before = index_path().read_bytes()
        code, out, err = self.run_cli("update", "--check", "--json")
        self.assertEqual((code, err), (0, ""))
        payload = json.loads(out)
        self.assertEqual(payload["status"], "up_to_date")
        self.assertIs(payload["up_to_date"], True)
        self.assertEqual(payload["counts"], {"added": 0, "modified": 0, "removed": 0})
        self.assertEqual((payload["added"], payload["modified"], payload["removed"]), ([], [], []))
        self.assertEqual(index_path().read_bytes(), stored_before)

        code, out, err = self.run_cli("update", "--check")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("index: up to date", out)
        self.assertIn("changes: +0 ~0 -0", out)

        # 4. Introduce added, modified, and removed entries -> exit 1, exact diff, disk untouched
        self.write(self.guides / "new-guide.md", "# New Guide\n\nBrand new content.\n")
        wardrobe = self.guides / "wardrobe.md"
        wardrobe.write_text(wardrobe.read_text(encoding="utf-8") + "\nUpdated line.\n", encoding="utf-8")
        (self.guides / "temp-remove.md").unlink()

        report = check_index()
        self.assertEqual(report["status"], "stale")
        self.assertIs(report["up_to_date"], False)
        self.assertEqual(report["added"], ["handbooks/new-guide"])
        self.assertEqual(report["modified"], ["handbooks/wardrobe"])
        self.assertEqual(report["removed"], ["handbooks/temp-remove"])
        self.assertEqual(report["counts"], {"added": 1, "modified": 1, "removed": 1})
        self.assertEqual(index_path().read_bytes(), stored_before)

        code, out, err = self.run_cli("update", "--check", "--json")
        self.assertEqual((code, err), (1, ""))
        payload = json.loads(out)
        self.assertEqual(payload["added"], ["handbooks/new-guide"])
        self.assertEqual(payload["modified"], ["handbooks/wardrobe"])
        self.assertEqual(payload["removed"], ["handbooks/temp-remove"])
        self.assertEqual(payload["counts"], {"added": 1, "modified": 1, "removed": 1})
        self.assertEqual(index_path().read_bytes(), stored_before)

        code, out, err = self.run_cli("update", "--check")
        self.assertEqual((code, err), (1, ""))
        self.assertIn("index: stale", out)
        self.assertIn("changes: +1 ~1 -1", out)
        self.assertIn("+ handbooks/new-guide", out)
        self.assertIn("~ handbooks/wardrobe", out)
        self.assertIn("- handbooks/temp-remove", out)
        self.assertEqual(index_path().read_bytes(), stored_before)

    def test_update_check_rejects_pull_combination(self):
        code, out, err = self.run_cli("update", "--check", "--pull")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("--check cannot be combined with --pull", err)

        code, out, err = self.run_cli("update", "--check", "--pull", "--json")
        self.assertEqual((code, err), (2, ""))
        self.assertIn("--check cannot be combined with --pull", json.loads(out)["error"])


    def test_open_unknown_key_suggested_keys(self):
        # Fuzzy typo returns suggested_keys in --json and preserves exit code 2
        code, out, err = self.run_cli("open", "wardrob", "--json")
        self.assertEqual((code, err), (2, ""))
        data = json.loads(out)
        self.assertIn("no entry named", data["error"])
        self.assertEqual(data["suggested_keys"], ["handbooks/wardrobe"])

        # Substring fallback finds close keys even when difflib cutoff misses
        code, out, err = self.run_cli("open", "backoff", "--json")
        self.assertEqual((code, err), (2, ""))
        data = json.loads(out)
        self.assertIn("workflows/routine-cheap-gate-and-backoff", data["suggested_keys"])

        code, _, err = self.run_cli("open", "backoff")
        self.assertEqual(code, 2)
        self.assertIn("did you mean:", err)
        self.assertIn("workflows/routine-cheap-gate-and-backoff", err)

        # Completely unrelated key returns empty suggested_keys list
        code, out, err = self.run_cli("open", "zzzz-no-match-9999", "--json")
        self.assertEqual((code, err), (2, ""))
        self.assertEqual(json.loads(out)["suggested_keys"], [])

    def test_tags_subcommand_filters_and_validation(self):
        # Basic text & JSON output
        code, out, err = self.run_cli("tags", "--json")
        self.assertEqual((code, err), (0, ""))
        all_tags = json.loads(out)
        self.assertIn({"tag": "retries", "entries": 1}, all_tags)

        code, out_txt, err = self.run_cli("tags")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("retries", out_txt)

        # --limit and --min-entries
        code, out, err = self.run_cli("tags", "--limit", "1", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(len(json.loads(out)), 1)

        code, out, err = self.run_cli("tags", "--min-entries", "5", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out), [])

        # --source and --category filters
        code, out, err = self.run_cli("tags", "--source", "library", "--json")
        self.assertEqual((code, err), (0, ""))
        lib_tags = {t["tag"] for t in json.loads(out)}
        self.assertIn("retries", lib_tags)

        code, out, err = self.run_cli("tags", "--category", "handbook", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("retries", {t["tag"] for t in json.loads(out)})

        # Invalid --min-entries / --limit exit 2 cleanly in text and --json
        for bad_args in (
            ("tags", "--min-entries", "0"),
            ("tags", "--min-entries", "-2", "--json"),
            ("tags", "--limit", "0"),
            ("tags", "--limit", "-1", "--json"),
        ):
            code, out_b, err_b = self.run_cli(*bad_args)
            self.assertEqual(code, 2, bad_args)
            if "--json" in bad_args:
                self.assertIn("error", json.loads(out_b))
            else:
                self.assertIn("positive integer", err_b)

    def test_categories_source_filter_text_json_and_tags(self):
        code, raw, err = self.run_cli("categories", "--source", "handbooks", "--json")
        self.assertEqual((code, err), (0, ""))
        items = json.loads(raw)
        self.assertTrue(items)
        self.assertTrue(all(item["sources"] == ["handbooks"] for item in items))

        code, text_out, err = self.run_cli("categories", "--source", "handbooks")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("handbooks", text_out)
        self.assertIn(f"{len(items)} categories,", text_out)

        code, tag_raw, err = self.run_cli("categories", "--tags", "--source", "handbooks", "--json")
        self.assertEqual((code, err), (0, ""))
        tag_items = json.loads(tag_raw)
        self.assertIsInstance(tag_items, list)

        code, empty_raw, err = self.run_cli("categories", "--source", "no-such-source", "--json")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(empty_raw), [])

    def test_open_repeatable_section_order_raw_json_and_missing(self):
        note_path = self.guides / "multi-sec.md"
        note_path.write_text(
            "# Multi Section\n\n"
            "## Alpha\nFirst body.\n\n"
            "## Beta\nSecond body.\n\n"
            "## Gamma\nThird body.\n",
            encoding="utf-8",
        )
        code, _, err = self.run_cli("update")
        self.assertEqual((code, err), (0, ""))

        # Multi-section text output preserves requested order (Gamma then Alpha)
        code, out, err = self.run_cli("open", "handbooks/multi-sec", "--section", "Gamma", "--section", "Alpha")
        self.assertEqual((code, err), (0, ""))
        self.assertIn("[poneglyph] handbooks/multi-sec · sections: Gamma, Alpha", out)
        self.assertLess(out.index("## Gamma"), out.index("## Alpha"))
        self.assertNotIn("## Beta", out)

        # Multi-section --raw omits header
        code, raw_out, err = self.run_cli("open", "handbooks/multi-sec", "--section", "Gamma", "--section", "Alpha", "--raw")
        self.assertEqual((code, err), (0, ""))
        self.assertNotIn("[poneglyph]", raw_out)
        self.assertEqual(raw_out.strip(), "## Gamma\nThird body.\n\n## Alpha\nFirst body.")

        # Multi-section --json returns "sections" list in requested order + combined "content"
        code, json_out, err = self.run_cli("open", "handbooks/multi-sec", "--section", "Gamma", "--section", "Alpha", "--json")
        self.assertEqual((code, err), (0, ""))
        data = json.loads(json_out)
        self.assertNotIn("section", data)
        self.assertEqual([s["title"] for s in data["sections"]], ["Gamma", "Alpha"])
        self.assertIn("Third body.", data["sections"][0]["content"])
        self.assertIn("First body.", data["sections"][1]["content"])
        self.assertLess(data["content"].index("## Gamma"), data["content"].index("## Alpha"))

        # Missing second section fails with Exit 1 + suggested_sections & available_sections
        code, out, err = self.run_cli("open", "handbooks/multi-sec", "--section", "Alpha", "--section", "Gama")
        self.assertEqual((code, out), (1, ""))
        self.assertIn("section not found in handbooks/multi-sec: Gama", err)
        self.assertIn("did you mean: Gamma", err)
        self.assertIn("available sections: Multi Section, Alpha, Beta, Gamma", err)

        code, json_err, err = self.run_cli("open", "handbooks/multi-sec", "--section", "Alpha", "--section", "Gama", "--json")
        self.assertEqual((code, err), (1, ""))
        err_data = json.loads(json_err)
        self.assertIn("Gamma", err_data["suggested_sections"])
        self.assertEqual(err_data["available_sections"], ["Multi Section", "Alpha", "Beta", "Gamma"])

        # Empty second --section exits 2 cleanly
        code, _, err = self.run_cli("open", "handbooks/multi-sec", "--section", "Alpha", "--section", "   ")
        self.assertEqual(code, 2)
        self.assertIn("--section must not be empty", err)

    def test_sources_check_and_update_check_format_github(self):
        # Default fixture includes a missing source -> ::error ... title=missing_directory:: and exit 1
        code_init, out_init, err_init = self.run_cli("sources", "check", "--format", "github")
        self.assertEqual((code_init, err_init), (1, ""))
        self.assertIn("::error ", out_init)
        self.assertIn("title=missing_directory::missing:", out_init)

        # Create the missing directory -> clean sources check --format github emits empty output, exit 0
        (self.tmp / "does-not-exist").mkdir()
        code, out, err = self.run_cli("sources", "check", "--format", "github")
        self.assertEqual((code, out.strip(), err), (0, "", ""))

        # Incompatible --json --format github on sources check -> exit 2
        code_bad_src, out_bad_src, err_bad_src = self.run_cli("sources", "check", "--json", "--format", "github")
        self.assertEqual((code_bad_src, err_bad_src), (2, ""))
        self.assertIn("--json cannot be combined with --format github", json.loads(out_bad_src)["error"])

        # Missing index -> update --check --format github emits ::error title=index-check:: and exits 1
        code_miss, out_miss, err_miss = self.run_cli("update", "--check", "--format", "github")
        self.assertEqual((code_miss, err_miss), (1, ""))
        self.assertIn("::error ", out_miss)
        self.assertIn("title=index-check::", out_miss)
        self.assertIn("missing", out_miss)

        # Build index -> update --check --format github is clean (empty stdout, exit 0)
        code_upd, _, err_upd = self.run_cli("update")
        self.assertEqual((code_upd, err_upd), (0, ""))
        code_ok, out_ok, err_ok = self.run_cli("update", "--check", "--format", "github")
        self.assertEqual((code_ok, out_ok.strip(), err_ok), (0, "", ""))

        # Mutate source -> stale index emits ::error title=index-check:: with +1 diff and exits 1
        (self.guides / "gh-stale-note.md").write_text("# Stale Note\n\nTriggers drift.\n", encoding="utf-8")
        code_stale, out_stale, err_stale = self.run_cli("update", "--check", "--format", "github")
        self.assertEqual((code_stale, err_stale), (1, ""))
        self.assertIn("title=index-check::index: stale (+1 ~0 -0", out_stale)

        # Incompatible flag combos on update -> exit 2
        code_no_chk, _, err_no_chk = self.run_cli("update", "--format", "github")
        self.assertEqual(code_no_chk, 2)
        self.assertIn("--format requires --check", err_no_chk)

        code_bad_upd, out_bad_upd, _ = self.run_cli("update", "--check", "--json", "--format", "github")
        self.assertEqual(code_bad_upd, 2)
        self.assertIn("--json cannot be combined with --format github", json.loads(out_bad_upd)["error"])

        # Broken source directory -> sources check --format github emits ::error ... title=missing_directory:: and exits 1
        missing_dir = self.tmp / "vanished-source"
        missing_dir.mkdir()
        code_add, _, err_add = self.run_cli("sources", "add", str(missing_dir), "--name", "vanished")
        self.assertEqual((code_add, err_add), (0, ""))
        missing_dir.rmdir()

        code_chk, out_chk, err_chk = self.run_cli("sources", "check", "--format", "github")
        self.assertEqual((code_chk, err_chk), (1, ""))
        self.assertIn("::error ", out_chk)
        self.assertIn("title=missing_directory::vanished:", out_chk)

if __name__ == "__main__":
    unittest.main()
