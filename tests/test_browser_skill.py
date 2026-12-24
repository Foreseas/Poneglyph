"""Tests for tools/build_browser_skill.py (browser skill package)."""

from __future__ import annotations

import importlib.util
import io
import json
import re
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "tools" / "build_browser_skill.py"
LIBRARY = "src/poneglyph/skill_library"
RAW_BASE = "https://raw.githubusercontent.com/Foreseas/Poneglyph/main/" + LIBRARY + "/"

spec = importlib.util.spec_from_file_location("build_browser_skill", SCRIPT)
bbs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bbs)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, text=True,
    ).stdout


@pytest.fixture(scope="module")
def built():
    out = {}
    for target in bbs.TARGETS:
        data, entries, skills = bbs.build(REPO, target)
        out[target] = (data, entries, skills)
    return out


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
        if not rel.startswith("catalog/") or rel == "catalog/index.md":
            continue
        lines = entries[name].decode("utf-8").splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"^- \*\*([^*]+)\*\* \((verified|partial|not checked)\): ", line)
            if m:
                found.append((m.group(1), m.group(2), lines[i + 1].strip()))
    return found


@pytest.mark.parametrize("target,prefix", [("claude", "poneglyph/"), ("gemini", "")])
def test_layout(built, target, prefix):
    _, entries, _ = built[target]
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


def test_same_content_for_both_targets(built):
    claude = {n[len("poneglyph/"):]: v for n, v in built["claude"][1].items()}
    assert claude == built["gemini"][1]


def test_limits(built):
    for target in bbs.TARGETS:
        data, entries, _ = built[target]
        assert len(entries) <= 100
        assert len(data) <= 100 * 1024 * 1024
        assert sum(len(v) for v in entries.values()) <= 100 * 1024 * 1024
        assert all(n.endswith(".md") for n in entries)


@pytest.mark.parametrize("target,prefix", [("claude", "poneglyph/"), ("gemini", "")])
def test_frontmatter_is_valid(built, target, prefix):
    text = built[target][1][prefix + "SKILL.md"].decode("utf-8")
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
        return
    loaded = yaml.safe_load("\n".join(lines[1:end]))
    assert loaded == {"name": "poneglyph", "description": desc}


def test_every_library_skill_exactly_once(built):
    names = library_names()
    assert len(names) > 1000
    for target, prefix in (("claude", "poneglyph/"), ("gemini", "")):
        entries = catalog_entries(built[target][1], prefix)
        counts = Counter(n for n, _, _ in entries)
        assert set(counts) == names
        assert all(c == 1 for c in counts.values())


def test_every_url_maps_to_a_tracked_file(built):
    tracked = set(git(REPO, "ls-tree", "-r", "--name-only", "HEAD", LIBRARY).splitlines())
    for name, _, url in catalog_entries(built["gemini"][1], ""):
        assert url == f"{RAW_BASE}{name}/SKILL.md"
        assert url[len("https://raw.githubusercontent.com/Foreseas/Poneglyph/main/"):] in tracked


def test_status_labels_match_the_library(built):
    for name, status, _ in catalog_entries(built["gemini"][1], ""):
        text = git(REPO, "show", f"HEAD:{LIBRARY}/{name}/SKILL.md")
        m = re.search(r'^  status:\s*"?([a-z-]+)"?\s*$', text, re.M)
        raw = m.group(1) if m else None
        expected = raw if raw in ("verified", "partial") else "not checked"
        assert status == expected, name


def test_verified_skills_included_in_full(built):
    entries = built["gemini"][1]
    verified = {n for n, s, _ in catalog_entries(entries, "") if s == "verified"}
    assert verified
    included = {n[len("verified/"):].split("/")[0] for n in entries if n.startswith("verified/")}
    assert included == verified
    for n in entries:
        if n.startswith("verified/"):
            assert entries[n] == git_bytes(f"{LIBRARY}/{n[len('verified/'):]}")


def git_bytes(path: str) -> bytes:
    return subprocess.run(["git", "-C", str(REPO), "show", f"HEAD:{path}"], check=True, capture_output=True).stdout


def test_deterministic_bytes(built, tmp_path):
    for target in bbs.TARGETS:
        again, _, _ = bbs.build(REPO, target)
        assert again == built[target][0]
        with zipfile.ZipFile(io.BytesIO(again)) as zf:
            infos = zf.infolist()
            assert [i.filename for i in infos] == sorted(i.filename for i in infos)
            assert all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in infos)
    runs = []
    for i in range(2):
        subprocess.run([sys.executable, str(SCRIPT), "--out-dir", str(tmp_path / str(i))], check=True, capture_output=True)
        runs.append({t: (tmp_path / str(i) / t / "poneglyph-skill.zip").read_bytes() for t in bbs.TARGETS})
    assert runs[0] == runs[1]


def test_nothing_outside_allowed_content(built):
    entries = built["gemini"][1]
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


def test_untracked_and_ignored_files_stay_out(tmp_path):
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
    assert b"verified/alpha-skill/notes.txt" not in entries
    assert "verified/alpha-skill/SKILL.md" in entries


def test_over_limit_exits_non_zero(tmp_path):
    ok = subprocess.run([sys.executable, str(SCRIPT), "--target", "gemini", "--out-dir", str(tmp_path / "ok")],
                        capture_output=True, text=True)
    assert ok.returncode == 0, ok.stderr
    bad = subprocess.run([sys.executable, str(SCRIPT), "--target", "gemini", "--out-dir", str(tmp_path / "bad"),
                          "--max-files", "10"], capture_output=True, text=True)
    assert bad.returncode != 0
    assert "limit is 10" in bad.stderr
    assert not (tmp_path / "bad" / "poneglyph-skill.zip").exists()


def test_dist_is_git_ignored():
    r = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", "dist/claude/poneglyph-skill.zip"])
    assert r.returncode == 0
