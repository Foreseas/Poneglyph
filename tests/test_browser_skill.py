"""Tests for tools/build_browser_skill.py (browser skill package)."""

from __future__ import annotations

import importlib.util
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
import zipfile
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "tools" / "build_browser_skill.py"
LIBRARY = "src/poneglyph/skill_library"
RAW_BASE = "https://raw.githubusercontent.com/Foreseas/Poneglyph/main/" + LIBRARY + "/"

spec = importlib.util.spec_from_file_location("build_browser_skill", SCRIPT)
bbs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bbs)

LAYOUTS = (("claude", "poneglyph/"), ("gemini", ""))


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, encoding="utf-8",
    ).stdout


def library_names() -> set[str]:
    names = set()
    for path in git(REPO, "ls-tree", "-r", "--name-only", "HEAD", LIBRARY).splitlines():
        rest = path[len(LIBRARY) + 1:]
        if rest.endswith("/SKILL.md") and rest.count("/") == 1:
            names.add(rest.split("/")[0])
    return names


def catalog_entries(entries: dict[str, bytes], prefix: str) -> list[tuple[str, str, str]]:
    found = []
    for name in sorted(entries):
        rel = name[len(prefix):]
        if not rel.startswith("catalog/") or rel in ("catalog/index.md", "catalog/names.md"):
            continue
        lines = entries[name].decode("utf-8").splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"^- \*\*([^*]+)\*\* \((verified|partial|not checked)\): ", line)
            if m:
                found.append((m.group(1), m.group(2), lines[i + 1].strip()))
    return found


def catalog_entries_by_file(entries: dict[str, bytes], prefix: str) -> dict[str, list[str]]:
    by_file: dict[str, list[str]] = {}
    for name in sorted(entries):
        rel = name[len(prefix):]
        if not rel.startswith("catalog/") or rel in ("catalog/index.md", "catalog/names.md"):
            continue
        by_file[rel] = re.findall(r"^- \*\*([^*]+)\*\* \(", entries[name].decode("utf-8"), re.M)
    return by_file


def git_bytes(path: str) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{path}"], check=True, capture_output=True).stdout


class BrowserSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = {target: bbs.build(REPO, target) for target in bbs.TARGETS}

    def tmp_path(self) -> Path:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return Path(folder.name)

    def test_layout(self):
        for target, prefix in LAYOUTS:
            with self.subTest(target=target):
                _, entries, _ = self.built[target]
                assert prefix + "SKILL.md" in entries
                if target == "claude":
                    assert all(n.startswith("poneglyph/") for n in entries)
                    tops = {n.split("/")[1] for n in entries}
                else:
                    assert "SKILL.md" in entries
                    assert not any(n.startswith("poneglyph/") for n in entries)
                    tops = {n.split("/")[0] for n in entries}
                assert tops <= {"SKILL.md", "catalog", "verified", "LICENSE.md"}
                assert prefix + "catalog/index.md" in entries
                assert prefix + "LICENSE.md" in entries
                assert entries[prefix + "LICENSE.md"] == (REPO / "LICENSE").read_bytes()

    def test_same_content_for_both_targets(self):
        claude = {n[len("poneglyph/"):]: v for n, v in self.built["claude"][1].items()}
        assert claude == self.built["gemini"][1]

    def test_limits(self):
        for target in bbs.TARGETS:
            data, entries, _ = self.built[target]
            assert len(entries) <= 100
            assert len(data) <= 100 * 1024 * 1024
            assert sum(len(v) for v in entries.values()) <= 100 * 1024 * 1024
            assert all(n.endswith(".md") for n in entries)

    def test_frontmatter_is_valid(self):
        for target, prefix in LAYOUTS:
            with self.subTest(target=target):
                text = self.built[target][1][prefix + "SKILL.md"].decode("utf-8")
                lines = text.splitlines()
                assert lines[0] == "---"
                end = lines[1:].index("---") + 1
                fields = dict(line.split(":", 1) for line in lines[1:end])
                assert fields["name"].strip() == "poneglyph"
                assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", fields["name"].strip())
                raw = fields["description"].strip()
                assert raw.startswith('"') and raw.endswith('"')
                desc = json.loads(raw)
                assert 0 < len(desc) <= 1024
                assert "\n".join(lines[end + 1:]).strip()
                assert bbs.check_frontmatter(text) == []
                try:
                    import yaml  # optional; the check above does not need it
                except ImportError:
                    continue
                loaded = yaml.safe_load("\n".join(lines[1:end]))
                assert loaded == {"name": "poneglyph", "description": desc}

    def test_every_library_skill_at_least_once_and_never_twice_in_one_file(self):
        names = library_names()
        assert len(names) > 1000
        for target, prefix in (("claude", "poneglyph/"), ("gemini", "")):
            by_file = catalog_entries_by_file(self.built[target][1], prefix)
            listed = {n for names_in_file in by_file.values() for n in names_in_file}
            assert listed == names
            for rel, names_in_file in by_file.items():
                counts = Counter(names_in_file)
                assert all(c == 1 for c in counts.values()), rel
            per_skill = Counter(n for names_in_file in by_file.values() for n in names_in_file)
            assert max(per_skill.values()) <= 2

    def test_other_is_small_and_catalog_files_are_not_large(self):
        entries = self.built["gemini"][1]
        by_file = catalog_entries_by_file(entries, "")
        other = {n for rel, names_in_file in by_file.items()
                 if rel == "catalog/other.md" or rel.startswith("catalog/other-") for n in names_in_file}
        assert len(other) <= 60
        for name, data in entries.items():
            if name.startswith("catalog/"):
                assert len(data) <= 60 * 1024, (name, len(data))
        for target in bbs.TARGETS:
            assert len(self.built[target][1]) <= 100

    def test_index_lists_topics_with_description_and_count(self):
        entries = self.built["gemini"][1]
        index = entries["catalog/index.md"].decode("utf-8")
        assert f"{len(library_names())} different skills" in index
        by_file = catalog_entries_by_file(entries, "")
        lines = [line for line in index.splitlines() if line.startswith("- ")]
        assert len(lines) >= 20
        mentioned = set()
        for line in lines:
            assert re.search(r"\(\d+ skills?\)", line), line
            mentioned |= set(re.findall(r"`(catalog/[^`]+\.md)`", line))
        assert mentioned == set(by_file)
        for topic, desc, _ in bbs.TABLE:
            if any(f"catalog/{topic}" in m for m in by_file):
                assert desc in index, topic

    def test_names_file_lists_every_skill_name(self):
        entries = self.built["gemini"][1]
        text = entries["catalog/names.md"].decode("utf-8")
        listed = {line.strip() for line in text.splitlines() if re.fullmatch(r"[a-z0-9-]+", line.strip())}
        assert listed == library_names()
        assert "**" not in text and "https://raw.githubusercontent.com/Foreseas/Poneglyph/main/src/poneglyph/skill_library/<name>/SKILL.md" in text

    def test_large_topic_is_split_by_subtopic(self):
        _, entries, skills = bbs.build(REPO, "gemini")
        bbs.assign_topics(skills)
        files = bbs.plan_catalog(skills, limit=20 * 1024)
        assert len(files) > len({f.topic for f in files})
        for f in files:
            assert len(bbs.build_topic(f.title, f.members).encode("utf-8")) <= 20 * 1024 or len(f.members) == 1
            if f.stem != f.topic:
                assert f.stem.startswith(f.topic + "-")
        listed = Counter(s.name for f in files for s in f.members)
        assert set(listed) == {s.name for s in skills}

    def test_skill_md_offers_grep_and_index_routes(self):
        text = self.built["gemini"][1]["SKILL.md"].decode("utf-8")
        assert "grep -rhi -A1" in text and "catalog/" in text
        assert "catalog/index.md" in text and "catalog/names.md" in text
        assert "## Topics" not in text
        desc = json.loads(text.splitlines()[2].split(":", 1)[1].strip())
        for word in ("security", "APIs", "databases"):
            assert word in desc

    def test_every_url_maps_to_a_tracked_file(self):
        tracked = set(git(REPO, "ls-tree", "-r", "--name-only", "HEAD", LIBRARY).splitlines())
        for name, _, url in catalog_entries(self.built["gemini"][1], ""):
            assert url == f"{RAW_BASE}{name}/SKILL.md"
            assert url[len("https://raw.githubusercontent.com/Foreseas/Poneglyph/main/"):] in tracked

    def test_status_labels_match_the_library(self):
        listed = catalog_entries(self.built["gemini"][1], "")
        content = bbs.head_files(REPO, sorted({f"{LIBRARY}/{name}/SKILL.md" for name, _, _ in listed}))
        for name, status, _ in listed:
            text = content[f"{LIBRARY}/{name}/SKILL.md"].decode("utf-8")
            m = re.search(r'^  status:\s*"?([a-z-]+)"?\s*$', text, re.M)
            raw = m.group(1) if m else None
            expected = raw if raw in ("verified", "partial") else "not checked"
            assert status == expected, name

    def test_verified_skills_included_in_full(self):
        entries = self.built["gemini"][1]
        verified = {n for n, s, _ in catalog_entries(entries, "") if s == "verified"}
        assert verified
        included = {n[len("verified/"):].split("/")[0] for n in entries if n.startswith("verified/")}
        assert included == verified
        for n in entries:
            if n.startswith("verified/"):
                assert entries[n] == git_bytes(f"{LIBRARY}/{n[len('verified/'):]}")

    def test_deterministic_bytes(self):
        tmp_path = self.tmp_path()
        for target in bbs.TARGETS:
            again, _, _ = bbs.build(REPO, target)
            assert again == self.built[target][0]
            with zipfile.ZipFile(io.BytesIO(again)) as zf:
                infos = zf.infolist()
                assert [i.filename for i in infos] == sorted(i.filename for i in infos)
                assert all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in infos)
        runs = []
        for i in range(2):
            subprocess.run([sys.executable, str(SCRIPT), "--out-dir", str(tmp_path / str(i))], check=True, capture_output=True)
            runs.append({t: (tmp_path / str(i) / t / "poneglyph-skill.zip").read_bytes() for t in bbs.TARGETS})
        assert runs[0] == runs[1]

    def test_nothing_outside_allowed_content(self):
        entries = self.built["gemini"][1]
        tracked = set(git(REPO, "ls-tree", "-r", "--name-only", "HEAD").splitlines())
        verified = {n for n, s, _ in catalog_entries(entries, "") if s == "verified"}
        for name, data in entries.items():
            if name.startswith("verified/"):
                src = f"{LIBRARY}/{name[len('verified/'):]}"
                assert src in tracked
                assert name.split("/")[1] in verified
                assert data == git_bytes(src)
            elif name == "LICENSE.md":
                assert data == git_bytes("LICENSE")
            else:
                assert name == "SKILL.md" or name.startswith("catalog/")
            data.decode("utf-8")

    def test_untracked_and_ignored_files_stay_out(self):
        tmp_path = self.tmp_path()
        repo = tmp_path / "repo"
        lib = repo / LIBRARY
        (lib / "alpha-skill").mkdir(parents=True)
        (lib / "alpha-skill" / "SKILL.md").write_text(
            '---\nname: alpha-skill\ndescription: "Do alpha things."\nmetadata:\n  tags: "pets"\n  status: "verified"\n---\n# Alpha\n',
            encoding="utf-8")
        (lib / "beta-skill").mkdir()
        (lib / "beta-skill" / "SKILL.md").write_text(
            "---\nname: beta-skill\ndescription: Do beta things.\nmetadata:\n  tags: \"pets\"\n---\n# Beta\n",
            encoding="utf-8")
        (repo / "LICENSE").write_text("MIT License\n", encoding="utf-8")
        (repo / ".gitignore").write_text("ignored-skill/\n", encoding="utf-8")
        git(repo, "init", "-q")
        git(repo, "add", "--", LIBRARY, "LICENSE", ".gitignore")
        git(repo, "commit", "-q", "-m", "init")
        (lib / "untracked-skill").mkdir()
        (lib / "untracked-skill" / "SKILL.md").write_text("---\nname: untracked-skill\ndescription: x\n---\n", encoding="utf-8")
        (lib / "ignored-skill").mkdir()
        (lib / "ignored-skill" / "SKILL.md").write_text("---\nname: ignored-skill\ndescription: x\n---\n", encoding="utf-8")
        (lib / "alpha-skill" / "notes.txt").write_text("untracked", encoding="utf-8")
        # An uncommitted edit to a tracked file must not get in either.
        (lib / "beta-skill" / "SKILL.md").write_text("---\nname: beta-skill\ndescription: CHANGED\n---\n", encoding="utf-8")
        _, entries, skills = bbs.build(repo, "gemini")
        names = {n for n, _, _ in catalog_entries(entries, "")}
        assert names == {"alpha-skill", "beta-skill"}
        catalog = b"".join(v for k, v in entries.items() if k.startswith("catalog/"))
        assert b"CHANGED" not in catalog
        assert "verified/alpha-skill/notes.txt" not in entries
        assert "verified/alpha-skill/SKILL.md" in entries

    def test_over_limit_exits_non_zero(self):
        tmp_path = self.tmp_path()
        ok = subprocess.run([sys.executable, str(SCRIPT), "--target", "gemini", "--out-dir", str(tmp_path / "ok")],
                            capture_output=True, encoding="utf-8", errors="replace")
        assert ok.returncode == 0, ok.stderr
        bad = subprocess.run([sys.executable, str(SCRIPT), "--target", "gemini", "--out-dir", str(tmp_path / "bad"),
                              "--max-files", "10"], capture_output=True, encoding="utf-8", errors="replace")
        assert bad.returncode != 0
        assert "limit is 10" in bad.stderr
        assert not (tmp_path / "bad" / "poneglyph-skill.zip").exists()

    def test_dist_is_git_ignored(self):
        r = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", "dist/claude/poneglyph-skill.zip"])
        assert r.returncode == 0


if __name__ == "__main__":
    unittest.main()
