"""Tests for tools/build_browser_skill.py (browser skill package)."""

from __future__ import annotations

import functools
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
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCRIPT = REPO / "tools" / "build_browser_skill.py"
LIBRARY = "src/poneglyph/skill_library"
RAW_BASE = "https://raw.githubusercontent.com/Foreseas/Poneglyph/main/" + LIBRARY + "/"

spec = importlib.util.spec_from_file_location("build_browser_skill", SCRIPT)
bbs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bbs)

LAYOUTS = (("claude", "poneglyph/"), ("gemini", ""))

_tracked_files_uncached = bbs.tracked_files
_head_files_uncached = bbs.head_files


@functools.cache
def _tracked_files_cached(repo: str) -> tuple[str, ...]:
    return tuple(_tracked_files_uncached(Path(repo)))


def tracked_files(repo: Path) -> list[str]:
    return list(_tracked_files_cached(str(Path(repo).resolve())))


@functools.cache
def _head_files_cached(repo: str, paths: tuple[str, ...]) -> tuple[tuple[str, bytes], ...]:
    return tuple(_head_files_uncached(Path(repo), list(paths)).items())


def head_files(repo: Path, paths: list[str]) -> dict[str, bytes]:
    return dict(_head_files_cached(str(Path(repo).resolve()), tuple(paths)))


# The builder reads git on every build and validation. Cache those reads for the tests.
bbs.tracked_files = tracked_files
bbs.head_files = head_files


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, encoding="utf-8",
    ).stdout


@functools.cache
def library_paths() -> tuple[str, ...]:
    return tuple(git(REPO, "ls-tree", "-r", "--name-only", "HEAD", LIBRARY).splitlines())


@functools.cache
def library_names() -> set[str]:
    names = set()
    for path in library_paths():
        rest = path[len(LIBRARY) + 1:]
        if rest.endswith("/SKILL.md") and rest.count("/") == 1:
            names.add(rest.split("/")[0])
    return names


@functools.cache
def built_package(target: str) -> tuple[bytes, dict[str, bytes], list]:
    return bbs.build(REPO, target)


def run_cli(*args: str, out_dir: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args, "--out-dir", str(out_dir)],
        capture_output=True, encoding="utf-8", errors="replace",
    )


@functools.cache
def cli_gemini_over_file_limit() -> tuple[int, str, bool]:
    """One CLI run of the over-limit Gemini build, shared by the tests that check that exit path."""
    folder = tempfile.TemporaryDirectory()
    try:
        tmp = Path(folder.name)
        bad = subprocess.run(
            [sys.executable, str(SCRIPT), "--target", "gemini", "--out-dir", str(tmp), "--max-files", "3"],
            capture_output=True, encoding="utf-8", errors="replace", timeout=300,
        )
        return bad.returncode, bad.stderr, (tmp / "poneglyph-skill.zip").exists()
    finally:
        folder.cleanup()


def catalog_entries(entries: dict[str, bytes], prefix: str) -> list[tuple[str, str | None, str]]:
    found = []
    for name in sorted(entries):
        rel = name[len(prefix):]
        if not rel.startswith("catalog/") or rel == "catalog/index.md" or bbs.is_names_file(rel):
            continue
        lines = entries[name].decode("utf-8").splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"^- \*\*([^*]+)\*\*(?: \(([^)]+)\))?: ", line)
            if m:
                found.append((m.group(1), m.group(2), lines[i + 1].strip()))
    return found


def catalog_entries_by_file(entries: dict[str, bytes], prefix: str) -> dict[str, list[str]]:
    by_file: dict[str, list[str]] = {}
    for name in sorted(entries):
        rel = name[len(prefix):]
        if not rel.startswith("catalog/") or rel == "catalog/index.md" or bbs.is_names_file(rel):
            continue
        by_file[rel] = re.findall(r"^- \*\*([^*]+)\*\*(?: \([^)]+\))?: ", entries[name].decode("utf-8"), re.M)
    return by_file


def claude_entries(test) -> dict[str, bytes]:
    return {n[len("poneglyph/"):]: v for n, v in test.built["claude"][1].items()}


@functools.cache
def files_at_head() -> dict[str, bytes]:
    """The whole library and the license as committed, read by one git process: one per file takes minutes."""
    paths = [*library_paths(), "LICENSE"]
    out = subprocess.run(["git", "-C", str(REPO), "cat-file", "--batch"], check=True, capture_output=True,
                         input="".join(f"HEAD:{path}\n" for path in paths).encode("utf-8")).stdout
    found, start = {}, 0
    for path in paths:  # "<object> blob <size>\n<content>\n" for each path
        line_end = out.index(b"\n", start)
        size = int(out[start:line_end].split()[2])
        found[path] = out[line_end + 1:line_end + 1 + size]
        start = line_end + 1 + size + 1
    assert start == len(out)
    return found


def git_bytes(path: str) -> bytes:
    return files_at_head()[path]


class BrowserSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = {target: built_package(target) for target in bbs.TARGETS}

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
                if target == "claude":
                    assert tops <= {"SKILL.md", "catalog", "verified", "LICENSE.md"}
                    assert prefix + "catalog/index.md" in entries
                else:
                    assert tops <= {"SKILL.md", "index.md", "index", "skills", "LICENSE.md"}
                    assert "index.md" in entries
                assert prefix + "LICENSE.md" in entries
                assert entries[prefix + "LICENSE.md"] == (REPO / "LICENSE").read_bytes()

    def test_claude_keeps_the_catalog_layout_and_gemini_is_self_contained(self):
        claude = {n[len("poneglyph/"):] for n in self.built["claude"][1]}
        gemini = set(self.built["gemini"][1])
        assert "catalog/index.md" in claude and "catalog/names.md" in claude
        assert not any(n.startswith("skills/") for n in claude)
        assert "index.md" in gemini and any(n.startswith("skills/") for n in gemini)
        assert not any(n.startswith("catalog/") or n.startswith("verified/") for n in gemini)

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
        for target, prefix in (("claude", "poneglyph/"),):
            by_file = catalog_entries_by_file(self.built[target][1], prefix)
            listed = {n for names_in_file in by_file.values() for n in names_in_file}
            assert listed == names
            for rel, names_in_file in by_file.items():
                counts = Counter(names_in_file)
                assert all(c == 1 for c in counts.values()), rel
            per_skill = Counter(n for names_in_file in by_file.values() for n in names_in_file)
            assert max(per_skill.values()) <= 2

    def test_other_is_small_and_catalog_files_are_not_large(self):
        entries = claude_entries(self)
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
        entries = claude_entries(self)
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

    def names_files(self, entries: dict[str, bytes]) -> dict[str, bytes]:
        return {rel: data for rel, data in entries.items() if bbs.is_names_file(rel)}

    def listed_names(self, entries: dict[str, bytes]) -> list[str]:
        listed = []
        for rel in sorted(self.names_files(entries)):
            listed += bbs.names_listed_in(entries[rel].decode("utf-8"))
        return listed

    def test_names_file_lists_every_skill_name(self):
        entries = claude_entries(self)
        names_files = self.names_files(entries)
        assert "catalog/names.md" in names_files
        listed = self.listed_names(entries)
        counts = Counter(listed)
        assert set(counts) == library_names()
        assert all(c == 1 for c in counts.values())
        text = "\n".join(data.decode("utf-8") for data in names_files.values())
        assert "**" not in text and "https://raw.githubusercontent.com/Foreseas/Poneglyph/main/src/poneglyph/skill_library/<name>/SKILL.md" in entries["catalog/names.md"].decode("utf-8")
        for rel, data in names_files.items():
            assert len(data) <= bbs.MAX_CATALOG_BYTES, (rel, len(data))
            if rel != "catalog/names.md":
                assert f"`{rel}`" in entries["catalog/names.md"].decode("utf-8")

    def test_large_topic_is_split_by_subtopic(self):
        skills = self.built["claude"][2]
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
        text = self.built["claude"][1]["poneglyph/SKILL.md"].decode("utf-8")
        assert "grep -rhi -A1" in text and "catalog/" in text
        assert "--exclude=names.md" in text and "--exclude=names-*.md" in text
        assert "catalog/index.md" in text and "catalog/names.md" in text
        assert "## Topics" not in text
        desc = json.loads(text.splitlines()[2].split(":", 1)[1].strip())
        for word in ("security", "APIs", "databases"):
            assert word in desc

    def test_every_url_maps_to_a_tracked_file(self):
        tracked = set(library_paths())
        for name, _, url in catalog_entries(claude_entries(self), ""):
            assert url == f"{RAW_BASE}{name}/SKILL.md"
            assert url[len("https://raw.githubusercontent.com/Foreseas/Poneglyph/main/"):] in tracked

    def test_only_compared_skills_have_a_status_label(self):
        listed = catalog_entries(claude_entries(self), "")
        content = head_files(REPO, sorted({f"{LIBRARY}/{name}/SKILL.md" for name, _, _ in listed}))
        for name, status, _ in listed:
            text = content[f"{LIBRARY}/{name}/SKILL.md"].decode("utf-8")
            m = re.search(r'^  status:\s*"?([a-z-]+)"?\s*$', text, re.M)
            raw = m.group(1) if m else None
            assert status == (raw if raw in ("verified", "partial") else None), name
        assert {status for _, status, _ in listed} == {"verified", "partial", None}

    def test_verified_skills_included_in_full(self):
        entries = claude_entries(self)
        verified = {n for n, s, _ in catalog_entries(entries, "") if s == "verified"}
        assert verified
        included = {n[len("verified/"):].split("/")[0] for n in entries if n.startswith("verified/")}
        assert included and included <= verified
        # An entry points to the full text exactly when it is in the package.
        catalog = "\n".join(v.decode("utf-8") for n, v in entries.items() if n.startswith("catalog/"))
        assert set(re.findall(r"Full text in this package: `verified/([^/`]+)/SKILL\.md`", catalog)) == included
        # A verified skill is left out only when its files would break the limit.
        tracked = library_paths()
        files_of = Counter(path[len(LIBRARY) + 1:].split("/")[0] for path in tracked)
        assert all(len(entries) + files_of[n] > 100 for n in verified - included)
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
        def one_process(i: int) -> dict[str, bytes]:
            result = run_cli(out_dir=tmp_path / str(i))
            assert result.returncode == 0, result.stderr
            return {t: (tmp_path / str(i) / t / "poneglyph-skill.zip").read_bytes() for t in bbs.TARGETS}

        with ThreadPoolExecutor(max_workers=2) as pool:
            runs = list(pool.map(one_process, range(2)))
        assert runs[0] == runs[1]

    def test_nothing_outside_allowed_content(self):
        entries = claude_entries(self)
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
        _, entries, skills = bbs.build(repo, "claude")
        entries = {n[len("poneglyph/"):]: v for n, v in entries.items()}
        names = {n for n, _, _ in catalog_entries(entries, "")}
        assert names == {"alpha-skill", "beta-skill"}
        catalog = b"".join(v for k, v in entries.items() if k.startswith("catalog/"))
        assert b"CHANGED" not in catalog
        assert "verified/alpha-skill/notes.txt" not in entries
        assert "verified/alpha-skill/SKILL.md" in entries

    def test_verified_skill_that_does_not_fit_is_listed_with_its_address(self):
        repo = self.tmp_path() / "repo"
        for name, references in (("big-skill", 3), ("small-skill", 0)):
            folder = repo / LIBRARY / name
            (folder / "references").mkdir(parents=True)
            (folder / "SKILL.md").write_text(
                f'---\nname: {name}\ndescription: "Do things."\nmetadata:\n  tags: "pets"\n  status: "verified"\n---\n# X\n',
                encoding="utf-8")
            for i in range(references):
                (folder / "references" / f"part-{i}.md").write_text("# Part\n", encoding="utf-8")
        (repo / "LICENSE").write_text("MIT License\n", encoding="utf-8")
        git(repo, "init", "-q")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", "init")
        _, everything, _ = bbs.build(repo, "claude")
        assert "poneglyph/verified/big-skill/references/part-2.md" in everything
        _, entries, _ = bbs.build(repo, "claude", max_files=len(everything) - 1)
        assert "poneglyph/verified/small-skill/SKILL.md" in entries
        assert not any(n.startswith("poneglyph/verified/big-skill/") for n in entries)
        catalog = b"".join(v for n, v in entries.items() if n.startswith("poneglyph/catalog/")).decode("utf-8")
        assert "**big-skill** (verified)" in catalog and f"{RAW_BASE}big-skill/SKILL.md" in catalog
        assert "`verified/big-skill" not in catalog
        assert "1 of the 2 skills marked `verified`" in entries["poneglyph/SKILL.md"].decode("utf-8")

    def test_over_limit_exits_non_zero(self):
        tmp_path = self.tmp_path()
        with ThreadPoolExecutor(max_workers=2) as pool:
            ok_future = pool.submit(run_cli, "--target", "gemini", out_dir=tmp_path / "ok")
            bad_future = pool.submit(cli_gemini_over_file_limit)
            ok = ok_future.result()
            returncode, stderr, zip_exists = bad_future.result()
        assert ok.returncode == 0, ok.stderr
        assert returncode != 0
        assert "limit is 3" in stderr
        assert not zip_exists

    def test_dist_is_git_ignored(self):
        r = subprocess.run(["git", "-C", str(REPO), "check-ignore", "-q", "dist/claude/poneglyph-skill.zip"])
        assert r.returncode == 0

    def test_names_list_splits_when_combined_data_exceeds_the_catalog_cap(self):
        """A real build with several hundred extra names stays inside the unchanged limits."""
        repo = self.tmp_path() / "repo"
        extra = 900
        names = []
        for i in range(extra):
            # Long names so a few hundred extra skills push the names data well past 60 KiB.
            name = f"extra-skill-{i:04d}-keeps-the-names-list-growing-past-the-old-single-file-cap"
            names.append(name)
            folder = repo / LIBRARY / name
            folder.mkdir(parents=True)
            # Distinct extra tags so a large topic catalog can split by sub-topic.
            tags = f"pets, batch-{i % 40:02d}" + (", health" if i % 7 == 0 else "")
            (folder / "SKILL.md").write_text(
                f'---\nname: {name}\ndescription: "Do extra things."\nmetadata:\n  tags: "{tags}"\n---\n# Extra\n',
                encoding="utf-8")
        (repo / "LICENSE").write_text("MIT License\n", encoding="utf-8")
        git(repo, "init", "-q")
        git(repo, "add", "--", LIBRARY, "LICENSE")
        git(repo, "commit", "-q", "-m", "init")
        data_first, raw_entries, skills = bbs.build(repo, "claude")
        entries = {n[len("poneglyph/"):]: v for n, v in raw_entries.items()}
        names_files = self.names_files(entries)
        combined = sum(len(data) for data in names_files.values())
        assert extra >= 300
        assert combined > bbs.MAX_CATALOG_BYTES, combined
        assert len(names_files) >= 2
        assert "catalog/names.md" in names_files
        for rel, data in names_files.items():
            assert len(data) <= bbs.MAX_CATALOG_BYTES, (rel, len(data))
        for rel, data in entries.items():
            if rel.startswith("catalog/"):
                assert len(data) <= bbs.MAX_CATALOG_BYTES, (rel, len(data))
        assert len(raw_entries) <= bbs.MAX_FILES
        listed = self.listed_names(entries)
        counts = Counter(listed)
        assert set(counts) == set(names) == {s.name for s in skills}
        assert all(c == 1 for c in counts.values())
        names_md = entries["catalog/names.md"].decode("utf-8")
        skill_md = entries["SKILL.md"].decode("utf-8")
        index_md = entries["catalog/index.md"].decode("utf-8")
        assert "catalog/names.md" in skill_md and "catalog/names.md" in index_md
        for rel in names_files:
            if rel != "catalog/names.md":
                assert f"`{rel}`" in names_md, rel
        data_again, entries_again, _ = bbs.build(repo, "claude")
        assert data_again == data_first
        assert entries_again == raw_entries


# ---------------------------------------------------------------- gemini: self-contained package

LIB_PREFIX = LIBRARY + "/"


@functools.cache
def library_files() -> dict[str, list[str]]:
    """Skill name -> tracked files of that skill at HEAD."""
    out: dict[str, list[str]] = {}
    for path in library_paths():
        rest = path[len(LIB_PREFIX):]
        if "/" in rest:
            out.setdefault(rest.split("/")[0], []).append(path)
    return {n: sorted(p) for n, p in out.items() if f"{LIB_PREFIX}{n}/SKILL.md" in p}


def split_frontmatter(data: bytes) -> tuple[bytes, bytes]:
    lines = data.split(b"\n")
    for i in range(1, len(lines)):
        if lines[i] == b"---":
            head = b"\n".join(lines[: i + 1]) + b"\n"
            return head, data[len(head):]
    return b"", data


def label_of(skill_md: bytes) -> str | None:
    front, _ = split_frontmatter(skill_md)
    m = re.search(rb'^  status:\s*"?(verified|partial)"?\s*$', front, re.M)
    return m.group(1).decode("utf-8") if m else None


def marked(text: str, begin: str, end: str) -> bytes | None:
    i = text.find(begin + "\n")
    if i < 0:
        return None
    i += len(begin) + 1
    j = text.find("\n" + end, i)
    if j < 0:
        return None
    return text[i:j + 1].encode("utf-8")


INDEX_LINE = re.compile(r'^- (\S+?)(?: \(([^)]+)\))?: `([^`]+)`, heading "([^"]+)"\.')


class GeminiSelfContainedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data, cls.entries, cls.skills = built_package("gemini")
        cls.library = library_files()

    def skill_blocks(self) -> dict[str, tuple[str, str]]:
        """Skill name -> (file, block text from its heading to the next skill heading)."""
        blocks: dict[str, tuple[str, str]] = {}
        self.block_counts: Counter = Counter()
        for name in sorted(self.entries):
            if not name.startswith("skills/"):
                continue
            text = self.entries[name].decode("utf-8")
            for part in re.split(r"^## Skill: ", text, flags=re.M)[1:]:
                skill = part.split("\n", 1)[0].strip()
                self.block_counts[skill] += 1
                blocks[skill] = (name, part)
        return blocks

    def index_lines(self) -> list[tuple[str, str | None, str, str]]:
        found = []
        for name in sorted(self.entries):
            if name.startswith("index/"):
                for line in self.entries[name].decode("utf-8").split("\n"):
                    m = INDEX_LINE.match(line)
                    if m:
                        found.append(m.groups())
        return found

    def omitted_names(self) -> set[str]:
        return {name for name, _ in bbs.GEMINI_OMITTED}

    def test_layout_and_limits(self):
        for required in ("SKILL.md", "index.md", "LICENSE.md"):
            assert required in self.entries
        assert len(self.entries) <= 100
        assert all(n.endswith(".md") for n in self.entries)
        assert all(b"\r" not in v for v in self.entries.values())
        assert self.entries["LICENSE.md"] == git_bytes("LICENSE")
        sizes = [len(v) for n, v in self.entries.items() if n.startswith("skills/")]
        assert sizes and max(sizes) <= 100 * 1024

    def test_every_included_skill_once_in_full_and_byte_identical(self):
        blocks = self.skill_blocks()
        included = set(self.library) - self.omitted_names()
        assert set(blocks) == included
        assert all(c == 1 for c in self.block_counts.values())
        assert len(included) + len(self.omitted_names()) == len(self.library)
        refs_checked = 0
        for skill, (_, block) in blocks.items():
            skill_md = git_bytes(f"{LIB_PREFIX}{skill}/SKILL.md")
            _, body = split_frontmatter(skill_md)
            got = marked(block, f"<!-- BEGIN SKILL TEXT: {skill} -->", f"<!-- END SKILL TEXT: {skill} -->")
            assert got == body, skill
            for p in self.library[skill]:
                if p == f"{LIB_PREFIX}{skill}/SKILL.md":
                    continue
                rel = p[len(f"{LIB_PREFIX}{skill}/"):]
                got = marked(block, f"<!-- BEGIN REFERENCE FILE: {skill}/{rel} -->",
                             f"<!-- END REFERENCE FILE: {skill}/{rel} -->")
                assert got == git_bytes(p), p
                assert f"### Reference file: {skill}/{rel}\n" in block, p
                refs_checked += 1
        assert refs_checked > 0

    def test_index_points_to_every_included_skill(self):
        blocks = self.skill_blocks()
        lines = self.index_lines()
        names = [n for n, _, _, _ in lines]
        assert len(names) == len(set(names))
        assert set(names) == set(blocks)
        for skill, _, path, heading in lines:
            assert path in self.entries, skill
            assert heading == f"Skill: {skill}"
            assert blocks[skill][0] == path, skill
            assert f"\n## {heading}\n" in "\n" + self.entries[path].decode("utf-8"), skill
        overview = self.entries["index.md"].decode("utf-8")
        for name in self.entries:
            if name.startswith("index/") or name.startswith("skills/"):
                assert f"`{name}`" in overview, name

    def test_only_compared_skills_have_a_status_in_index_and_at_the_skill(self):
        blocks = self.skill_blocks()
        index_status = {n: s for n, s, _, _ in self.index_lines()}
        seen = Counter()
        for skill, (_, block) in blocks.items():
            expected = label_of(git_bytes(f"{LIB_PREFIX}{skill}/SKILL.md"))
            head = block[: block.index("- Reference files of this skill: ")]
            m = re.fullmatch(r"\S+\n\n(?:- Status: ([^\n]+)\n(?:- Not covered: [^\n]+\n)?)?", head)
            assert m, (skill, head)
            assert m.group(1) == expected, skill
            assert index_status[skill] == expected, skill
            seen[expected] += 1
        assert set(seen) == {"verified", "partial", None}

    def test_no_review_notes_of_skills_that_were_not_compared(self):
        """A skill without a label stands there without a remark; the metadata of the files stays out."""
        for name, text in self.generated_text().items():
            assert not re.search(r"unverified|^  (status|not-checked|evaluation|tags): ", text, re.M), name

    def test_reference_files_and_relative_links_are_explained(self):
        for skill, (_, block) in self.skill_blocks().items():
            refs = [p for p in self.library[skill] if p != f"{LIB_PREFIX}{skill}/SKILL.md"]
            if refs:
                assert "they are not separate files in this package" in block, skill
            else:
                assert "- Reference files of this skill: none." in block, skill

    def generated_text(self) -> dict[str, str]:
        out = {}
        for name, data in self.entries.items():
            if name == "LICENSE.md":
                continue
            text = data.decode("utf-8")
            if name.startswith("skills/"):
                text = re.sub(r"<!-- BEGIN (SKILL TEXT|REFERENCE FILE): [^>]+-->\n.*?\n<!-- END \1: [^>]+-->",
                              "", text, flags=re.S)
            if name.startswith("index/"):
                text = "\n".join(INDEX_LINE.match(ln).group(0) if INDEX_LINE.match(ln) else ln
                                  for ln in text.split("\n"))
            out[name] = text
        return out

    def test_generated_parts_have_no_external_address_or_fetch_instruction(self):
        generated = self.generated_text()
        assert any(n.startswith("skills/") for n in generated)
        for name, text in generated.items():
            assert not re.search(r"https?://|www\.|githubusercontent", text, re.I), name
            assert not re.search(r"\b(fetch|download|retrieve)\w*\s+(the|its|their)\b", text, re.I), name
            assert "raw url" not in text.lower(), name
        skill_md = self.entries["SKILL.md"].decode("utf-8")
        assert "self-contained" in skill_md
        desc = json.loads(skill_md.splitlines()[2].split(":", 1)[1].strip())
        assert "self-contained" in desc and "full text" in desc

    def test_omitted_skills_exist_and_are_listed_with_a_reason(self):
        for name, reason in bbs.GEMINI_OMITTED:
            assert name in self.library, name
            assert reason.strip(), name
            for fname in ("SKILL.md", "index.md"):
                assert f"- {name}: {reason}" in self.entries[fname].decode("utf-8"), (name, fname)
        if not bbs.GEMINI_OMITTED:
            assert "No skill was left out" in self.entries["index.md"].decode("utf-8")

    def test_omitted_skill_is_named_in_the_package_and_not_included(self):
        victim = sorted(set(self.library) - self.omitted_names())[0]
        _, entries, _ = bbs.build(REPO, "gemini", omitted=(*bbs.GEMINI_OMITTED, (victim, "test reason")))
        blocks = [n for n in entries if n.startswith("skills/")
                  and f"\n## Skill: {victim}\n" in entries[n].decode("utf-8")]
        assert blocks == []
        index = b"".join(v for n, v in entries.items() if n.startswith("index/")).decode("utf-8")
        assert not re.search(rf"^- {re.escape(victim)}(?: \(|: )", index, re.M)
        for fname in ("SKILL.md", "index.md"):
            assert f"- {victim}: test reason" in entries[fname].decode("utf-8")

    def test_skill_with_files_that_are_not_text_must_be_omitted(self):
        _, by_dir = bbs.read_library(REPO)
        with_other = sorted(name for name, paths in by_dir.items() if any(not p.endswith(".md") for p in paths))
        assert set(with_other) <= self.omitted_names(), with_other
        if not with_other:
            self.skipTest("no library skill ships files besides Markdown")
        with self.assertRaises(bbs.BuildError) as ctx:
            bbs.build(REPO, "gemini", omitted=())
        assert with_other[0] in str(ctx.exception) and "GEMINI_OMITTED" in str(ctx.exception)

    def test_unknown_omitted_name_fails(self):
        with self.assertRaises(bbs.BuildError) as ctx:
            bbs.build(REPO, "gemini", omitted=(("no-such-skill-in-the-library", "gone"),))
        assert "not in the library" in str(ctx.exception)
        with self.assertRaises(bbs.BuildError):
            bbs.build(REPO, "gemini", omitted=((sorted(self.library)[0], "  "),))

    def test_file_limit_is_enforced(self):
        returncode, stderr, zip_exists = cli_gemini_over_file_limit()
        assert returncode == 1, stderr
        assert "limit is 3" in stderr
        assert not zip_exists
        entries = dict(self.entries)
        for i in range(101 - len(entries)):
            entries[f"skills/extra-{i:03d}.md"] = b"extra\n"
        assert len(entries) == 101
        problems = bbs.validate_gemini(bbs.write_zip(entries), REPO, self.skills)
        assert any("101 files, limit is 100" in p for p in problems), problems

    def test_changed_skill_text_is_detected(self):
        entries = dict(self.entries)
        target = sorted(n for n in entries if n.startswith("skills/"))[0]
        text = entries[target]
        i = text.index(b"<!-- BEGIN SKILL TEXT: ")
        j = text.index(b"\n", i) + 1
        entries[target] = text[:j] + b"changed " + text[j:]
        problems = bbs.validate_gemini(bbs.write_zip(entries), REPO, self.skills)
        assert any("skill text differs" in p for p in problems), problems

    def test_generated_fetch_instruction_or_raw_url_is_detected(self):
        for injected in (b"\nFor every other skill, fetch the full raw URL printed in the entry.\n",
                         b"\nhttps://raw.githubusercontent.com/Foreseas/Poneglyph/main/x/SKILL.md\n"):
            for fname in ("SKILL.md", "index.md"):
                entries = dict(self.entries)
                entries[fname] = entries[fname] + injected
                problems = bbs.validate_gemini(bbs.write_zip(entries), REPO, self.skills)
                assert any("generated text mentions" in p for p in problems), (fname, injected, problems)

    def test_upgraded_status_is_detected(self):
        entries = dict(self.entries)
        lines = self.index_lines()
        victim = next(n for n, s, _, _ in lines if s is None)
        for name in list(entries):
            if name.startswith("index/"):
                entries[name] = entries[name].replace(f"\n- {victim}: ".encode(), f"\n- {victim} (verified): ".encode())
        problems = bbs.validate_gemini(bbs.write_zip(entries), REPO, self.skills)
        assert any("index status" in p for p in problems), problems


if __name__ == "__main__":
    unittest.main()
