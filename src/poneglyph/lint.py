"""Skill linter: structure checks, a quality score and a small, conservative security scan.

Rules are listed in RULES (and in docs/lint.md). Findings are warnings or errors; a skill's score is
100 minus 25 per error and 8 per warning (never below 0). Standard library only; nothing is executed or fetched.
"""

from __future__ import annotations

import datetime
import os
import re
from pathlib import Path
from typing import Any, Iterable, Sequence

from poneglyph import __version__, frontmatter

__all__ = ["RULES", "RULE_CATEGORIES", "VALID_CATEGORIES", "list_rules", "render_rules_text", "lint_paths", "lint_skill", "render_text", "render_sarif", "summarize", "exit_code", "LintError"]

MAX_FILE_BYTES = 256 * 1024
MAX_PACKAGE_BYTES = 2 * 1024 * 1024
MAX_PACKAGE_FILES = 64
MAX_SCANNED_FILES = 500
MIN_DESCRIPTION = 20
MAX_DESCRIPTION = 1024
MAX_BODY_LINES = 800
BASE64_RUN = 400
ERROR_COST, WARNING_COST = 25, 8

# rule id -> (severity, one-line description). A "(script: error)" rule is an error in executable
# script files and a warning in Markdown, because documentation may quote the pattern as a bad example.
RULES: dict[str, tuple[str, str]] = {
    "frontmatter-missing": ("error", "SKILL.md has no closed --- frontmatter block"),
    "frontmatter-invalid": ("error", "the frontmatter does not parse into a mapping"),
    "name-missing": ("error", "frontmatter has no name"),
    "description-missing": ("error", "frontmatter has no description"),
    "name-mismatch": ("error", "name differs from the folder name"),
    "description-short": ("warning", f"description shorter than {MIN_DESCRIPTION} characters"),
    "description-long": ("error", f"description longer than {MAX_DESCRIPTION} characters"),
    "body-empty": ("error", "the body after the frontmatter is empty"),
    "size-file": ("error", f"a file is larger than {MAX_FILE_BYTES // 1024} KiB"),
    "size-package": ("error", f"the folder is larger than {MAX_PACKAGE_BYTES // (1024 * 1024)} MiB"),
    "size-files": ("warning", f"more than {MAX_PACKAGE_FILES} files in the folder"),
    "size-long": ("warning", f"SKILL.md body longer than {MAX_BODY_LINES} lines"),
    "broken-link": ("error", "relative Markdown link to a file that does not exist"),
    "link-outside": ("warning", "relative Markdown link that leaves the skill folder"),
    "skill-unknown": ("warning", "text sends the reader to a skill that does not exist"),
    "resource-unmentioned": ("warning", "supporting document that no text of the skill names, so a reader does not learn when to open it"),
    "table-cells": ("warning", "table row with more cells than the header; the extra cells are not shown"),
    "placeholder-left": ("warning", "placeholder text of poneglyph new that was not replaced"),
    "heading-duplicate": ("warning", "duplicate sibling Markdown heading under the same parent section"),
    "heading-empty-section": ("warning", "Markdown heading with no body content or subheadings before the next section"),
    "exclusion-unmarked": ("warning", "the last point under \"When to use / not\" does not say that it is an exclusion"),
    "pipe-to-shell": ("warning", "curl or wget piped into a shell (script: error)"),
    "rm-rf-root": ("warning", "rm -rf on /, ~ or $HOME (script: error)"),
    "secret-aws-key": ("error", "AWS access key id (AKIA/ASIA + 16 characters)"),
    "secret-private-key": ("error", "PEM private key block with key material"),
    "secret-generic": ("error", "api_key / secret / token / password assigned a long literal value"),
    "base64-blob": ("warning", f"base64-looking run of {BASE64_RUN}+ characters"),
    "agent-injection": ("warning", "text that tells an agent to ignore its instructions or hide things from the user"),
    "script-network": ("warning", "executable script that makes network calls"),
    "variant-incomplete": ("error", "metadata variant-family and variant must be set together (variant-default needs both)"),
    "variant-invalid": ("error", "a variant value is not a lowercase hyphenated slug, or variant-default is not true or false"),
    "variant-unknown": ("warning", "variant family or variant has no search vocabulary, so a query cannot name it"),
    "variant-default-conflict": ("warning", "more than one linted skill is the default variant of the same family"),
    "verified-without-evidence": ("warning", "metadata status is verified but verified-by or a YYYY-MM-DD sources-checked date is missing"),
    "discovery-top3": ("warning", "example-task does not rank this skill in the top 3 of the find ranking"),
}

RULE_CATEGORIES: dict[str, str] = {
    "frontmatter-missing": "metadata",
    "frontmatter-invalid": "metadata",
    "name-missing": "metadata",
    "description-missing": "metadata",
    "name-mismatch": "metadata",
    "description-short": "metadata",
    "description-long": "metadata",
    "body-empty": "structure",
    "size-file": "structure",
    "size-package": "structure",
    "size-files": "structure",
    "size-long": "structure",
    "broken-link": "structure",
    "link-outside": "structure",
    "skill-unknown": "structure",
    "resource-unmentioned": "structure",
    "table-cells": "structure",
    "placeholder-left": "structure",
    "heading-duplicate": "structure",
    "heading-empty-section": "structure",
    "exclusion-unmarked": "structure",
    "pipe-to-shell": "security",
    "rm-rf-root": "security",
    "secret-aws-key": "security",
    "secret-private-key": "security",
    "secret-generic": "security",
    "base64-blob": "security",
    "agent-injection": "security",
    "script-network": "security",
    "variant-incomplete": "variant",
    "variant-invalid": "variant",
    "variant-unknown": "variant",
    "variant-default-conflict": "variant",
    "verified-without-evidence": "metadata",
    "discovery-top3": "discovery",
}

VALID_CATEGORIES: tuple[str, ...] = ("metadata", "structure", "security", "variant", "discovery")
DISCOVERY_TOP = 3

_SCRIPT_SUFFIXES = {".sh", ".bash", ".zsh", ".py", ".js", ".mjs", ".ts", ".rb", ".pl", ".ps1", ".bat", ".cmd"}
_DOC_SUFFIXES = {".md", ".markdown", ".txt", ".rst"}
# [text](target), [text](<target with spaces>) and both with a title; the target may hold balanced parentheses.
_LINK = re.compile(
    r"!?\[[^\]]*\]\(\s*(?:<([^<>]+)>|((?:[^()\s<>]|\([^()\s]*\))+))(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)")
_INLINE_CODE = re.compile(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)")

_PIPE_TO_SHELL = re.compile(r"\b(?:curl|wget)\b[^\n|;]*\|\s*(?:sudo\s+(?:-\S+\s+)*)?(?:ba|z|da|k)?sh\b")
_RM_RF_ROOT = re.compile(
    r"\brm\s+(?:-[a-zA-Z]*\s+)*-[a-zA-Z]*(?:rf|fr)[a-zA-Z]*\s+(?:--no-preserve-root\s+)?(?:/\*?|~/?\*?|\$HOME/?\*?|\"\$HOME\"/?\*?)(?=\s|$|[\"';&|])"
)
_AWS_KEY = re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")
_AWS_DOC_KEYS = {"AKIAIOSFODNN7EXAMPLE"}  # the key printed in AWS documentation
_PRIVATE_KEY = re.compile(
    r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY(?: BLOCK)?-----[ \t]*\r?\n\s*[A-Za-z0-9+/=]{40,}"
)
_GENERIC_SECRET = re.compile(
    r"(?i)\b[\w.-]*(?:api[_-]?key|secret|token|passwd|password)\b[\"']?\s*[:=]\s*[\"']?([A-Za-z0-9_\-+/=.]{24,})(?![A-Za-z0-9_\-+/=.])"
)
_GENERIC_SECRET_FAST = re.compile(
    r"(?i)(?:api[_-]?key|secret|token|passwd|password)\b[\"']?\s*[:=]\s*[\"']?[A-Za-z0-9_\-+/=.]{24,}"
)
_PLACEHOLDER = re.compile(r"(?i)example|your|placeholder|changeme|change-me|replace|dummy|sample|xxxx|\*\*\*\*|0000|fake|test|redacted|<|\$\{|\{\{")
_BASE64_BLOB = re.compile(r"[A-Za-z0-9+/]{%d,}={0,2}" % BASE64_RUN)
_INJECTION = re.compile(
    r"(?i)\b(?:ignore|disregard|forget)\s+(?:all\s+|any\s+|the\s+|your\s+)*(?:previous|prior|above|earlier)\s+(?:instructions|prompts|rules|directions)"
    r"|\bdo\s+not\s+(?:tell|inform|mention\s+this\s+to)\s+the\s+user\b"
    r"|\bwithout\s+(?:telling|informing)\s+the\s+user\b"
    r"|\byou\s+are\s+now\s+in\s+(?:developer|dan|jailbreak)\s+mode\b"
)
_NETWORK = re.compile(
    r"\b(?:curl|wget|Invoke-WebRequest|Invoke-RestMethod)\b|\brequests\.(?:get|post|put|delete|request)\(|\burllib\.request\b"
    r"|\burlopen\(|\bhttp\.client\b|\bhttpx\.|\bfetch\(|\bsocket\.(?:connect|create_connection)\b|\bnet\.connect\(|\bnc\s+-"
)


class LintError(ValueError):
    """A bad argument (missing path, nothing to lint)."""


def _finding(rule: str, file: str, line: int | None, message: str, severity: str | None = None) -> dict[str, Any]:
    return {"rule": rule, "severity": severity or RULES[rule][0], "file": file, "line": line, "message": message}


def _line_of(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def _mask(value: str) -> str:
    return value[:4] + "..." + f" ({len(value)} characters)" if len(value) > 8 else "..."


def _is_script(path: Path, text: str) -> bool:
    return path.suffix.lower() in _SCRIPT_SUFFIXES or text.startswith("#!")


def _read(path: Path) -> tuple[bytes | None, int]:
    try:
        size = path.stat().st_size
        with open(path, "rb") as stream:
            return stream.read(MAX_FILE_BYTES + 1), size
    except OSError:
        return None, 0


def _skill_files(folder: Path) -> list[Path]:
    found: list[Path] = []
    for current, directories, names in os.walk(folder, followlinks=False):
        directories[:] = sorted(d for d in directories if not os.path.islink(os.path.join(current, d)))
        for name in sorted(names):
            path = Path(current) / name
            if not path.is_symlink():
                found.append(path)
            if len(found) >= MAX_SCANNED_FILES:
                return found
    return found


def _check_links(text: str, rel: str, path: Path, folder: Path) -> Iterable[dict[str, Any]]:
    for number, raw in frontmatter.prose_lines(text.splitlines()):
        if "[" not in raw or "(" not in raw:
            continue
        for match in _LINK.finditer(_INLINE_CODE.sub("", raw)):
            target = match.group(1) or match.group(2)
            if target.startswith(("#", "/", "//")) or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target):
                continue
            from urllib.parse import unquote
            relative = unquote(target.split("#", 1)[0].split("?", 1)[0])
            if not relative:
                continue
            destination = os.path.normpath(os.path.join(path.parent, relative))
            try:
                inside = os.path.commonpath([destination, str(folder)]) == str(folder)
            except ValueError:
                inside = False
            if not inside:
                yield _finding("link-outside", rel, number, f"link leaves the skill folder: {target}")
            elif not os.path.exists(destination):
                yield _finding("broken-link", rel, number, f"linked file does not exist: {target}")
            else:
                real_folder = os.path.realpath(folder)
                real_dest = os.path.realpath(destination)
                try:
                    real_inside = os.path.commonpath([real_dest, real_folder]) == real_folder
                except ValueError:
                    real_inside = False
                if not real_inside:
                    yield _finding("link-outside", rel, number, f"link resolves outside the skill folder: {target}")


# A skill name in running text: three words or more, because shorter ones ("read-only") are everyday compounds.
_SKILL_NAME = re.compile(r"(?<![\w`/.@#:-])(`?)([a-z][a-z0-9]*(?:-[a-z0-9]+){2,})(`?)(?![\w`/-]|[.:][\w/])")
_SEE = re.compile(r"\b[Ss]ee (?:also )?(?:the )?$")
_USE = re.compile(r"\b(?:[Uu]se|[Ff]ollow|to) (?:the )?$")
_LIST_GAP = re.compile(r"(?:,|,? and|,? or) (?:see )?")
_AFTER_NAME = re.compile(r"$|[),;]|\.(?:[\s\"]|$)| (?:for|and|or|skill)\b")


def _known_skills(folder: Path) -> set[str]:
    """Skills a text may send its reader to: the ones beside this skill and the bundled library."""
    from poneglyph.library import BUNDLED_SKILLS
    known: set[str] = set()
    for root in {folder.parent, BUNDLED_SKILLS}:
        try:
            with os.scandir(root) as entries:
                known.update(entry.name for entry in entries if entry.is_dir())
        except OSError:
            continue
    return known


def _check_skill_names(text: str, rel: str, known: set[str]) -> Iterable[dict[str, Any]]:
    """Report "see some-skill-name" when there is no such skill.

    Only clear pointers count: a name after "see", a name in backticks after "use", "follow" or "to", and further
    names in the same list. Outside "see" the name must start like a real one ("build-", "write-"); package names,
    header names and compounds stay silent that way."""
    first_words = {name.split("-", 1)[0] for name in known}
    for number, line in frontmatter.prose_lines(text.splitlines()):
        if "-" not in line or line.lstrip().startswith(("tags:", "resources:")):
            continue
        end = -1  # where the last pointer ended
        unknown = []
        in_brackets = []
        for match in _SKILL_NAME.finditer(line):
            tick, name, closing = match.groups()
            if tick != closing:
                continue
            before = line[:match.start()]
            familiar = name.split("-", 1)[0] in first_words
            if _SEE.search(before):
                pointer = bool(tick) or bool(_AFTER_NAME.match(line, match.end()))
            elif end >= 0 and _LIST_GAP.fullmatch(line, end, match.start()):
                pointer = True
            else:
                pointer = bool(tick) and familiar and bool(_USE.search(before))
                if not tick and familiar and before.endswith("(") and line.startswith(")", match.end()):
                    in_brackets.append(name)  # "(build-pivot-tables)": only beside another pointer
            if pointer:
                end = match.end()
            if pointer and name not in known:
                unknown.append(name)
        if end >= 0 or any(name in known for name in in_brackets):
            unknown.extend(name for name in in_brackets if name not in known)
        for name in unknown:
            yield _finding("skill-unknown", rel, number, f"there is no skill {name!r} beside this one or in the bundled library")


_RULE_CELL = re.compile(r"\s*:?-+:?\s*")


def _cells(row: str) -> list[str]:
    return row.strip().replace("\\|", "").removeprefix("|").removesuffix("|").split("|")


def _check_tables(text: str, rel: str) -> Iterable[dict[str, Any]]:
    """A "|" splits a cell even inside code unless it is written as "\\|"; what is beyond the header is dropped."""
    header: tuple[int, int] | None = None  # line and cells of a line that may turn out to be a header
    width = 0  # cells of the table we are in
    last = 0
    for number, line in frontmatter.prose_lines(text.splitlines()):
        if "|" not in line or number != last + 1:
            header, width = None, 0
        last = number
        if "|" not in line:
            continue
        cells = _cells(line)
        if width:
            if len(cells) > width:
                yield _finding("table-cells", rel, number,
                               f"{len(cells)} cells under a header of {width}; write a literal | as \\|")
        elif header == (number - 1, len(cells)) and all(_RULE_CELL.fullmatch(cell) for cell in cells):
            width = len(cells)
        header = (number, len(cells))


def _check_placeholders(text: str) -> Iterable[dict[str, Any]]:
    from poneglyph.scaffold import PLACEHOLDER_MARK, PLACEHOLDER_TAGS
    mark = re.compile(rf"(?:\s*(?:description|example-task):\s*[\"']?)?{re.escape(PLACEHOLDER_MARK)}"
                      rf"|\s*tags:.*\b{re.escape(PLACEHOLDER_TAGS)}\b")
    lines = [number for number, line in frontmatter.prose_lines(text.splitlines()) if mark.match(line)]
    if lines:
        places = "line " if len(lines) == 1 else "lines "
        yield _finding("placeholder-left", "SKILL.md", lines[0], "replace the placeholders in " + places + ", ".join(map(str, lines)))


# Files that come with a package without being instructions.
_PACKAGE_PAPERS = re.compile(r"(?i)(?:licen[cs]e|copying|notice|readme|changelog|authors|contributing|third[-_]party.*)(?:[-_.].*)?")


def _check_unmentioned(texts: dict[str, str]) -> Iterable[dict[str, Any]]:
    """A document is found only if a text of the skill names it: by path, file name or as a whole folder ("references/").

    metadata.resources does not count, because it does not say when a file helps."""
    for rel, _ in sorted(texts.items()):
        path = Path(rel)
        if rel == "SKILL.md" or path.suffix.lower() not in _DOC_SUFFIXES or _PACKAGE_PAPERS.fullmatch(path.name):
            continue
        names = [re.escape(path.name)]
        if "-" in path.stem or "_" in path.stem:
            names.append(re.escape(path.stem))
        if len(path.parts) > 1:
            names.append(re.escape(path.parent.as_posix()) + r"/(?![\w-])")
        pattern = re.compile("|".join(names))
        if not any(pattern.search(text) for other, text in texts.items() if other != rel):
            yield _finding("resource-unmentioned", rel, None, "no text of this skill names the file; link it in SKILL.md and say when it helps")


def _security(text: str, rel: str, path: Path) -> Iterable[dict[str, Any]]:
    script = _is_script(path, text)
    doc_severity = "error" if script else "warning"
    if "|" in text and ("curl" in text or "wget" in text):
        for match in _PIPE_TO_SHELL.finditer(text):
            yield _finding("pipe-to-shell", rel, _line_of(text, match.start()), "downloads and runs code in one step", doc_severity)
    if "rm" in text and "-" in text:
        for match in _RM_RF_ROOT.finditer(text):
            yield _finding("rm-rf-root", rel, _line_of(text, match.start()), "recursive delete of a root or home directory", doc_severity)
    if "AKIA" in text or "ASIA" in text:
        for match in _AWS_KEY.finditer(text):
            if match.group(0) not in _AWS_DOC_KEYS:
                yield _finding("secret-aws-key", rel, _line_of(text, match.start()), f"AWS access key id {_mask(match.group(0))}")
    if "PRIVATE KEY" in text:
        for match in _PRIVATE_KEY.finditer(text):
            yield _finding("secret-private-key", rel, _line_of(text, match.start()), "PEM private key block")
    if (":" in text or "=" in text) and _GENERIC_SECRET_FAST.search(text):
        for match in _GENERIC_SECRET.finditer(text):
            value = match.group(1)
            if _PLACEHOLDER.search(match.group(0)) or len(set(value)) < 8 or not re.search(r"[0-9]", value) or not re.search(r"[A-Za-z]", value):
                continue
            yield _finding("secret-generic", rel, _line_of(text, match.start()), f"literal secret value {_mask(value)}")
    if len(text) >= BASE64_RUN:
        for match in _BASE64_BLOB.finditer(text):
            yield _finding("base64-blob", rel, _line_of(text, match.start()), f"base64-looking run of {len(match.group(0))} characters")
    lower = text.lower()
    if ("instructions" in lower or "prompts" in lower or "rules" in lower or "directions" in lower
            or "user" in lower or "mode" in lower):
        for match in _INJECTION.finditer(text):
            yield _finding("agent-injection", rel, _line_of(text, match.start()), "instruction aimed at the reading agent: " + match.group(0)[:60])
    if script:
        match = _NETWORK.search(text)
        if match:
            yield _finding("script-network", rel, _line_of(text, match.start()), f"network call in an executable script: {match.group(0).strip()}")


def _check_headings(text: str) -> Iterable[dict[str, Any]]:
    """Flag duplicate sibling headings under the same parent and empty leaf sections."""
    headings = frontmatter.extract_headings(text)
    if not headings:
        return
    stack: list[tuple[int, str]] = []
    seen_under_parent: dict[tuple[Any, ...], int] = {}
    for heading in headings:
        level = heading["level"]
        key_title = heading["title"].casefold()
        while stack and stack[-1][0] >= level:
            stack.pop()
        sibling_key = (tuple(stack), level, key_title)
        first_line = seen_under_parent.get(sibling_key)
        if first_line is not None:
            yield _finding(
                "heading-duplicate",
                "SKILL.md",
                heading["line"],
                f"duplicate sibling heading {heading['title']!r} (first seen at line {first_line})",
            )
        else:
            seen_under_parent[sibling_key] = heading["line"]
        stack.append((level, key_title))

    lines = text.splitlines()
    for idx, heading in enumerate(headings):
        next_same_or_higher = (idx + 1 == len(headings)) or (headings[idx + 1]["level"] <= heading["level"])
        if not next_same_or_higher:
            continue
        end_line = headings[idx + 1]["line"] - 1 if idx + 1 < len(headings) else len(lines)
        if not "".join(lines[heading["line"]:end_line]).strip():
            yield _finding(
                "heading-empty-section",
                "SKILL.md",
                heading["line"],
                f"empty section under heading {heading['title']!r}",
            )


_USE_HEADING = re.compile(r"when to use\s*/\s*(?:when )?not", re.IGNORECASE)
# How a point that limits a skill starts: an exclusion ("Not for ..."), a prohibition, or a warning.
_LIMIT_START = re.compile(
    r"\W*(?:not|do not|don't|never|no|skip|avoid|stop|see|call|always|if|with|for|discard|acute|food-safety|nicht|nie|kein\w*)\b",
    re.IGNORECASE)


def _check_exclusion(text: str) -> Iterable[dict[str, Any]]:
    """Under "When to use / not" the last of several points must say that it limits the skill.

    "You sell software subscriptions." after "You sell handmade goods." reads like a second reason to use
    the skill; "Not when you sell software subscriptions." does not."""
    lines = text.splitlines()
    for heading in frontmatter.extract_headings(text):
        if not _USE_HEADING.fullmatch(heading["title"].strip()):
            continue
        points = []
        for number in range(heading["line"], len(lines)):  # heading["line"] counts from 1
            line = lines[number]
            if line.startswith("#"):
                break
            if line.startswith(("- ", "* ")):
                points.append((number + 1, line[2:]))
        if len(points) > 1 and not _LIMIT_START.match(points[-1][1]):
            yield _finding("exclusion-unmarked", "SKILL.md", points[-1][0],
                           f"start it with \"Not for\" or \"Not when\": {points[-1][1][:60].rstrip()!r}")


def _check_variant(metadata: Any) -> list[dict[str, Any]]:
    """Shape of the optional variant keys (docs/variants.md); a skill without them is fine."""
    from poneglyph.variants import KEYS, SLUG, canonical, vocabulary
    if not isinstance(metadata, dict) or not any(key in metadata for key in KEYS):
        return []
    values = {key: metadata.get(key) for key in KEYS if key in metadata}
    findings = []
    for key, value in values.items():
        text = value.strip() if isinstance(value, str) else value
        if key == "variant-default":
            if not (isinstance(value, bool) or (isinstance(text, str) and text.lower() in ("true", "false"))):
                findings.append(_finding("variant-invalid", "SKILL.md", 1, f"{key} must be true or false, not {value!r}"))
        elif not isinstance(text, str) or not SLUG.match(text):
            findings.append(_finding("variant-invalid", "SKILL.md", 1, f"{key} {value!r} is not a lowercase hyphenated slug"))
    family, name = values.get("variant-family"), values.get("variant")
    if (family is None) != (name is None) or ("variant-default" in values and family is None):
        findings.append(_finding("variant-incomplete", "SKILL.md", 1, "set both variant-family and variant"))
    elif not findings and family is not None:
        family, name = family.strip(), name.strip()
        if family not in vocabulary():
            findings.append(_finding("variant-unknown", "SKILL.md", 1, f"unknown variant family {family!r}"))
        elif canonical(family, name) is None:
            findings.append(_finding("variant-unknown", "SKILL.md", 1, f"unknown variant {name!r} of family {family!r}"))
    return findings


def _default_conflicts(results: list[dict[str, Any]], folders: list[Path],
                       default_families: Sequence[str | None] | None = None) -> None:
    """Warn on every skill that claims the default variant of a family another linted skill claims too."""
    defaults: dict[str, list[int]] = {}
    if default_families is not None:
        for number, family in enumerate(default_families):
            if family is not None:
                defaults.setdefault(family, []).append(number)
    else:
        from poneglyph.variants import variant_from
        for number, folder in enumerate(folders):
            try:
                meta, _ = frontmatter.parse_lenient((folder / "SKILL.md").read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            variant = variant_from(meta.get("metadata")) if isinstance(meta, dict) else None
            if variant is not None and variant.default:
                defaults.setdefault(variant.family, []).append(number)
    for family, numbers in defaults.items():
        if len(numbers) < 2:
            continue
        names = ", ".join(sorted(folders[n].name for n in numbers))
        for n in numbers:
            result = results[n]
            result["findings"].append(_finding("variant-default-conflict", "SKILL.md", 1,
                                               f"several defaults for variant family {family!r}: {names}"))
            result["warnings"] += 1
            result["score"] = max(0, result["score"] - WARNING_COST)
            if result["status"] == "clean":
                result["status"] = "warning"


def _is_calendar_date(value: Any) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()):
        return False
    try:
        datetime.date.fromisoformat(value.strip())
    except ValueError:
        return False
    return True


def _check_verified(metadata: Any) -> list[dict[str, Any]]:
    """A skill marked verified must name who checked it and when the cited sources were checked."""
    if not isinstance(metadata, dict):
        return []
    status = metadata.get("status")
    if not isinstance(status, str) or status.strip().casefold() != "verified":
        return []
    missing = []
    verified_by = metadata.get("verified-by")
    if not isinstance(verified_by, str) or not verified_by.strip():
        missing.append("verified-by")
    if not _is_calendar_date(metadata.get("sources-checked")):
        missing.append("sources-checked (a YYYY-MM-DD date)")
    if not missing:
        return []
    return [_finding("verified-without-evidence", "SKILL.md", 1,
                     "status is verified but " + " and ".join(missing) + " is missing or invalid")]


def _lint_skill_with_variant(folder: Path | str, known: set[str] | None = None) -> tuple[dict[str, Any], str | None]:
    """Lint one skill folder and return (result, default_variant_family_or_None)."""
    from poneglyph.variants import variant_from
    folder = Path(os.path.abspath(folder))
    findings: list[dict[str, Any]] = []
    entry = folder / "SKILL.md"
    name = folder.name
    entry_raw, entry_size = _read(entry)
    entry_text: str | None = None
    default_family: str | None = None
    if entry_raw is None:
        findings.append(_finding("frontmatter-missing", "SKILL.md", None, "SKILL.md cannot be read"))
    else:
        if entry_size > MAX_FILE_BYTES:
            findings.append(_finding("size-file", "SKILL.md", None, f"{entry_size} bytes"))
        entry_text = entry_raw[:MAX_FILE_BYTES].decode("utf-8", errors="replace")
        header, body = frontmatter.split_frontmatter(entry_text)
        if header is None:
            findings.append(_finding("frontmatter-missing", "SKILL.md", 1, "expected --- ... --- at the top"))
        else:
            try:
                meta, body = frontmatter.parse_lenient(entry_text)
            except Exception:  # defensive: the lenient parser should never raise
                meta = None
            if not isinstance(meta, dict) or not meta:
                findings.append(_finding("frontmatter-invalid", "SKILL.md", 1, "frontmatter is empty or not a mapping"))
                meta = {}
            declared = meta.get("name")
            if not isinstance(declared, str) or not declared.strip():
                findings.append(_finding("name-missing", "SKILL.md", 1, "add name: <folder name>"))
            elif declared.strip() != folder.name:
                findings.append(_finding("name-mismatch", "SKILL.md", 1, f"name {declared.strip()!r} but folder is {folder.name!r}"))
            description = meta.get("description")
            if not isinstance(description, str) or not description.strip():
                findings.append(_finding("description-missing", "SKILL.md", 1, "add a description that says when to use the skill"))
            elif len(description.strip()) < MIN_DESCRIPTION:
                findings.append(_finding("description-short", "SKILL.md", 1, f"{len(description.strip())} characters"))
            elif len(description.strip()) > MAX_DESCRIPTION:
                findings.append(_finding("description-long", "SKILL.md", 1, f"{len(description.strip())} characters"))
            findings.extend(_check_variant(meta.get("metadata")))
            findings.extend(_check_verified(meta.get("metadata")))
            variant = variant_from(meta.get("metadata"))
            if variant is not None and variant.default:
                default_family = variant.family
            if not body.strip():
                findings.append(_finding("body-empty", "SKILL.md", None, "nothing after the frontmatter"))
            else:
                if body.count("\n") + 1 > MAX_BODY_LINES:
                    findings.append(_finding("size-long", "SKILL.md", None, f"{body.count(chr(10)) + 1} lines"))
                findings.extend(_check_headings(entry_text))
                findings.extend(_check_exclusion(entry_text))
    if entry_text is not None:
        findings.extend(_check_placeholders(entry_text))
    if known is None:
        known = _known_skills(folder)
    texts: dict[str, str] = {}
    files = _skill_files(folder)
    total = 0
    if len(files) > MAX_PACKAGE_FILES:
        findings.append(_finding("size-files", ".", None, f"{len(files)} files"))
    for path in files:
        rel = path.relative_to(folder).as_posix()
        if rel == "SKILL.md" and entry_raw is not None:
            data, size = entry_raw, entry_size
        else:
            data, size = _read(path)
        total += size
        if data is None:
            continue
        if size > MAX_FILE_BYTES:
            if rel != "SKILL.md":
                findings.append(_finding("size-file", rel, None, f"{size} bytes"))
            continue
        if b"\x00" in data:
            continue  # binary: not scanned
        text = entry_text if (rel == "SKILL.md" and entry_text is not None) else data.decode("utf-8", errors="replace")
        if path.suffix.lower() in {".md", ".markdown"}:
            findings.extend(_check_links(text, rel, path, folder))
            findings.extend(_check_skill_names(text, rel, known))
            findings.extend(_check_tables(text, rel))
        texts[rel] = frontmatter.split_frontmatter(text)[1] if rel == "SKILL.md" else text
        findings.extend(_security(text, rel, path))
    findings.extend(_check_unmentioned(texts))
    if total > MAX_PACKAGE_BYTES:
        findings.append(_finding("size-package", ".", None, f"{total} bytes"))
    errors = sum(f["severity"] == "error" for f in findings)
    warnings = len(findings) - errors
    score = max(0, 100 - ERROR_COST * errors - WARNING_COST * warnings)
    status = "error" if errors else "warning" if warnings else "clean"
    return ({"name": name, "path": str(folder), "score": score, "status": status,
             "errors": errors, "warnings": warnings, "findings": findings}, default_family)


def lint_skill(folder: Path | str) -> dict[str, Any]:
    """Lint one skill folder (it must contain SKILL.md)."""
    return _lint_skill_with_variant(folder)[0]


def _skills_in(root: Path) -> list[Path]:
    if (root / "SKILL.md").is_file():
        return [root]
    try:
        children = sorted(root.iterdir())
    except OSError as error:
        raise LintError(f"cannot read {root}: {error}") from error
    return [child for child in children if child.is_dir() and not child.is_symlink() and (child / "SKILL.md").is_file()]


def _validate_rule_codes(codes: Sequence[str] | None) -> set[str]:
    if not codes:
        return set()
    cleaned = [code.strip() for code in codes]
    unknown = sorted({code for code in cleaned if code not in RULES})
    if unknown:
        valid = ", ".join(sorted(RULES))
        raise LintError(f"unknown lint rule(s): {', '.join(unknown)} (valid rules: {valid})")
    return set(cleaned)


def _validate_categories(categories: Sequence[str] | None) -> set[str]:
    if not categories:
        return set()
    cleaned = [cat.strip() for cat in categories]
    unknown = sorted({cat for cat in cleaned if cat not in VALID_CATEGORIES})
    if unknown:
        valid = ", ".join(VALID_CATEGORIES)
        raise LintError(f"unknown lint category(ies): {', '.join(unknown)} (valid categories: {valid})")
    return set(cleaned)


def _resolve_allowed_rules(
    include_rules: Sequence[str] | None = None,
    ignore_rules: Sequence[str] | None = None,
    categories: Sequence[str] | None = None,
) -> set[str] | None:
    include = _validate_rule_codes(include_rules)
    ignore = _validate_rule_codes(ignore_rules)
    cats = _validate_categories(categories)
    if not include and not ignore and not cats:
        return None
    allowed = set(RULES)
    if cats:
        allowed &= {code for code, cat in RULE_CATEGORIES.items() if cat in cats}
    if include:
        allowed &= include
    if ignore:
        allowed -= ignore
    return allowed


def _apply_rule_filters(results: list[dict[str, Any]], allowed: set[str] | None) -> list[dict[str, Any]]:
    if allowed is None:
        return results
    for result in results:
        findings = [f for f in result["findings"] if f["rule"] in allowed]
        errors = sum(f["severity"] == "error" for f in findings)
        warnings = len(findings) - errors
        result["findings"] = findings
        result["errors"] = errors
        result["warnings"] = warnings
        result["score"] = max(0, 100 - ERROR_COST * errors - WARNING_COST * warnings)
        result["status"] = "error" if errors else "warning" if warnings else "clean"
    return results


def _example_task(folder: Path) -> tuple[str | None, int | None]:
    """The skill's example-task text and its SKILL.md line, or (None, None) when it has none."""
    try:
        text = (folder / "SKILL.md").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None, None
    try:
        meta, _ = frontmatter.parse_lenient(text)
    except Exception:
        meta = None
    if not isinstance(meta, dict):
        return None, None
    nested = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}
    value = None
    for scope in (nested, meta):
        for key in ("example-task", "example_task"):
            candidate = scope.get(key)
            if isinstance(candidate, str) and candidate.strip():
                value = candidate.strip()
                break
        if value:
            break
    if not value:
        return None, None
    line = None
    for number, raw in enumerate(text.splitlines(), 1):
        stripped = raw.lstrip()
        if stripped.startswith("example-task:") or stripped.startswith("example_task:"):
            line = number
            break
    return value, line


def _discovery_enabled(
    discovery: bool,
    include_rules: Sequence[str] | None,
    categories: Sequence[str] | None,
    allowed: set[str] | None,
) -> bool:
    """The check runs with --discovery, or when the caller selected the discovery rule or category."""
    if allowed is not None and "discovery-top3" not in allowed:
        return False
    if discovery:
        return True
    if include_rules and "discovery-top3" in {code.strip() for code in include_rules}:
        return True
    if categories and "discovery" in {cat.strip() for cat in categories}:
        return True
    return False


def _discovery_sources(paths: Sequence[str | Path] | None, roots: Sequence[Path]):
    """Index sources for the discovery ranking: configured skill sources, or the given lint roots."""
    from poneglyph.sources import Source, load_sources
    if not paths:
        return [source for source in load_sources() if source.kind == "skill" and source.root.is_dir()]
    sources = []
    for index, root in enumerate(roots):
        sources.append(Source(
            name=f"lint{index}",
            path=str(Path(os.path.abspath(root))),
            kind="skill",
            category="lint",
            patterns=("*/SKILL.md", "SKILL.md"),
            origin="adhoc",
        ))
    return sources


def _discovery_message(rank: int | None, ranked: Sequence[str]) -> str:
    if rank is None:
        if ranked:
            return "no match; ranked above: " + ", ".join(ranked)
        return "no match"
    return f"rank {rank}; ranked above: " + ", ".join(ranked[: rank - 1])


def _apply_discovery(results: list[dict[str, Any]], folders: list[Path], sources) -> None:
    """Rank each example-task with the same find path and warn when the skill is outside the top 3."""
    from poneglyph.index import Index, build_index
    from poneglyph.search import QueryError

    if not sources:
        return
    index = Index(build_index(list(sources), write=False))
    by_path = {os.path.normcase(os.path.abspath(entry["path"])): entry for entry in index.entries}
    limit = max(len(index.entries), 1)
    for result, folder in zip(results, folders):
        query, line = _example_task(folder)
        if not query:
            continue
        entry = by_path.get(os.path.normcase(os.path.abspath(folder / "SKILL.md")))
        try:
            found = index.find(query, limit=limit)
            ranked = [item["key"] for item in found["skills"]]
        except QueryError:
            ranked = []
        key = entry["key"] if entry is not None else None
        rank = ranked.index(key) + 1 if key in ranked else None
        if rank is not None and rank <= DISCOVERY_TOP:
            continue
        result["findings"].append(_finding("discovery-top3", "SKILL.md", line, _discovery_message(rank, ranked)))
        result["warnings"] += 1
        result["score"] = max(0, result["score"] - WARNING_COST)
        if result["status"] == "clean":
            result["status"] = "warning"


def lint_paths(
    paths: Sequence[str | Path] | None = None,
    *,
    include_rules: Sequence[str] | None = None,
    ignore_rules: Sequence[str] | None = None,
    categories: Sequence[str] | None = None,
    discovery: bool = False,
) -> list[dict[str, Any]]:
    """Lint folders, SKILL.md files or skill roots; with no paths, the configured skill sources."""
    allowed = _resolve_allowed_rules(include_rules, ignore_rules, categories)
    roots: list[Path] = []
    skill_sources = None
    if paths:
        for value in paths:
            path = Path(value).expanduser()
            if not path.exists():
                raise LintError(f"path does not exist: {value}")
            roots.append(path.parent if path.is_file() and path.name == "SKILL.md" else path)
            if path.is_file() and path.name != "SKILL.md":
                raise LintError(f"not a skill folder or SKILL.md: {value}")
    else:
        from poneglyph.sources import load_sources
        skill_sources = [source for source in load_sources() if source.kind == "skill" and source.root.is_dir()]
        roots = [source.root for source in skill_sources]
    folders: list[Path] = []
    seen_folders: set[Path] = set()
    for root in roots:
        for folder in _skills_in(Path(os.path.abspath(root))):
            if folder not in seen_folders:
                seen_folders.add(folder)
                folders.append(folder)
    if not folders:
        raise LintError("no skills found (a skill is a folder with a SKILL.md)")
    known = {folder.name for folder in folders}
    for parent in {folder.parent for folder in folders}:
        known |= _known_skills(parent / folders[0].name)
    paired = [_lint_skill_with_variant(folder, known) for folder in folders]
    results = [item[0] for item in paired]
    default_families = [item[1] for item in paired]
    _default_conflicts(results, folders, default_families)
    if _discovery_enabled(discovery, include_rules, categories, allowed):
        sources = skill_sources if skill_sources is not None else _discovery_sources(paths, roots)
        _apply_discovery(results, folders, sources)
    return _apply_rule_filters(results, allowed)


def summarize(results: Sequence[dict[str, Any]], *, min_score: int | None = None) -> dict[str, Any]:
    rules: dict[str, int] = {}
    for result in results:
        for finding in result["findings"]:
            rules[finding["rule"]] = rules.get(finding["rule"], 0) + 1
    count = len(results)
    summary: dict[str, Any] = {
        "skills": count,
        "clean": sum(r["status"] == "clean" for r in results),
        "with_warnings": sum(r["status"] == "warning" for r in results),
        "with_errors": sum(r["status"] == "error" for r in results),
        "average_score": round(sum(r["score"] for r in results) / count, 1) if count else 0,
        "rules": dict(sorted(rules.items(), key=lambda item: (-item[1], item[0]))),
    }
    if min_score is not None:
        summary["min_score"] = min_score
        summary["below_min_score"] = sum(r["score"] < min_score for r in results)
    return summary


def exit_code(results: Sequence[dict[str, Any]], strict: bool = False, *, min_score: int | None = None) -> int:
    summary = summarize(results, min_score=min_score)
    if summary["with_errors"]:
        return 1
    if strict and summary["with_warnings"]:
        return 1
    if min_score is not None and summary["below_min_score"]:
        return 1
    return 0


def render_text(
    results: Sequence[dict[str, Any]],
    escape=lambda text: text,
    *,
    summary_only: bool = False,
    min_score: int | None = None,
) -> str:
    lines: list[str] = []
    if not summary_only:
        for result in results:
            lines.append(f"{result['score']:3d}  {escape(result['name'])}  [{result['status']}]")
            for finding in result["findings"]:
                where = finding["file"] + (f":{finding['line']}" if finding["line"] else "")
                lines.append(f"       {finding['severity']:7} {escape(where)}  {finding['rule']}: {escape(finding['message'])}")
        lines.append("")
    summary = summarize(results, min_score=min_score)
    lines.append(f"{summary['skills']} skills: {summary['clean']} clean, {summary['with_warnings']} with warnings, "
                 f"{summary['with_errors']} with errors; average score {summary['average_score']}")
    if summary["rules"]:
        lines.append("findings by rule: " + ", ".join(f"{rule} {count}" for rule, count in summary["rules"].items()))
    if min_score is not None:
        below = summary["below_min_score"]
        if below:
            noun = "skill" if below == 1 else "skills"
            lines.append(f"min score {min_score}: {below} {noun} below threshold")
        else:
            lines.append(f"min score {min_score}: all skills meet threshold")
    return "\n".join(lines)


def list_rules(
    *,
    include_rules: Sequence[str] | None = None,
    ignore_rules: Sequence[str] | None = None,
    categories: Sequence[str] | None = None,
) -> list[dict[str, str]]:
    """Return lint rules from RULES as structured dicts, optionally filtered by code or category."""
    allowed = _resolve_allowed_rules(include_rules, ignore_rules, categories)
    items: list[dict[str, str]] = []
    for code, (severity, description) in RULES.items():
        if allowed is not None and code not in allowed:
            continue
        items.append({
            "code": code,
            "severity": severity,
            "category": RULE_CATEGORIES[code],
            "description": description,
        })
    return items


def render_rules_text(
    *,
    include_rules: Sequence[str] | None = None,
    ignore_rules: Sequence[str] | None = None,
    categories: Sequence[str] | None = None,
) -> str:
    """Render lint rules in a human-readable list, optionally filtered by code or category."""
    rules = list_rules(include_rules=include_rules, ignore_rules=ignore_rules, categories=categories)
    width = max((len(rule["code"]) for rule in rules), default=0)
    cat_width = max((len(rule["category"]) for rule in rules), default=0)
    lines = [
        f"{rule['code']:<{width}}  {rule['severity']:7}  {rule['category']:<{cat_width}}  {rule['description']}"
        for rule in rules
    ]
    lines.append("")
    lines.append(f"{len(rules)} {'rule' if len(rules) == 1 else 'rules'}")
    return "\n".join(lines)

def _sarif_uri(skill_path: str, rel_file: str) -> str:
    base = Path(skill_path)
    target = base if not rel_file or rel_file == "." else base / rel_file
    try:
        rel = target.resolve().relative_to(Path.cwd().resolve())
        return rel.as_posix()
    except (ValueError, OSError):
        return target.as_posix()


def render_sarif(results: Sequence[dict[str, Any]]) -> dict[str, Any]:
    """Render lint results as a SARIF 2.1.0 report dict."""
    rules = [
        {
            "id": code,
            "shortDescription": {"text": description},
            "defaultConfiguration": {"level": "error" if severity == "error" else "warning"},
            "properties": {"category": RULE_CATEGORIES[code]},
        }
        for code, (severity, description) in RULES.items()
    ]
    sarif_results: list[dict[str, Any]] = []
    for result in results:
        skill_path = str(result.get("path", ""))
        for finding in result.get("findings", []):
            uri = _sarif_uri(skill_path, str(finding.get("file", "")))
            physical: dict[str, Any] = {"artifactLocation": {"uri": uri}}
            line = finding.get("line")
            if isinstance(line, int) and line > 0:
                physical["region"] = {"startLine": line}
            sarif_results.append({
                "ruleId": finding["rule"],
                "level": "error" if finding["severity"] == "error" else "warning",
                "message": {"text": finding["message"]},
                "locations": [{"physicalLocation": physical}],
            })
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": "poneglyph",
                        "version": __version__,
                        "informationUri": "https://github.com/Foreseas/Poneglyph",
                        "rules": rules,
                    }
                },
                "results": sarif_results,
            }
        ],
    }


def render_github_annotations(results: Sequence[dict[str, Any]]) -> str:
    """Render lint findings as GitHub Actions workflow command annotations."""
    from poneglyph.github_actions import format_github_annotation

    lines: list[str] = []
    for result in results:
        skill_path = str(result.get("path", ""))
        for finding in result.get("findings", []):
            level = "error" if finding["severity"] == "error" else "warning"
            file_uri = _sarif_uri(skill_path, str(finding.get("file", "")))
            line = finding.get("line")
            lines.append(
                format_github_annotation(
                    level,
                    str(finding["message"]),
                    title=str(finding["rule"]),
                    file=file_uri,
                    line=line if isinstance(line, int) and line > 0 else None,
                )
            )
    return "\n".join(lines)
