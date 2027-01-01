"""SKILL.md frontmatter parsing: a strict reader for the bundled library format
and a tolerant reader for Markdown files.

Strict format (the portable library format, checked by "poneglyph validate"):

* the file starts with a "---" line and the block is closed by "---";
* top-level keys are name, description, license, compatibility, allowed-tools
  and one "metadata:" mapping; keys match [a-z][a-z0-9-]*;
* metadata entries are indented by exactly two spaces;
* values are single-line scalars; unquoted values may not contain ": " or " #";
* name is a lowercase hyphenated slug (1..64), description has 1..1024
  characters, metadata.version is numeric major.minor.patch, the body is not empty.

The tolerant reader accepts the YAML subset Markdown frontmatter actually uses: nested
mappings with any indentation, "- item" lists, [a, b] flow lists, quoted
strings and folded or literal block scalars (">", ">-", "|"). It never fails:
anything it cannot read is skipped, and a file without frontmatter is all body.
No YAML is executed.
"""

from __future__ import annotations

import difflib
import json
import re
from typing import Any, Iterable, Iterator, Sequence

__all__ = [
    "FormatError", "NAME_PATTERN", "VERSION_PATTERN", "split_frontmatter",
    "parse_strict", "parse_lenient", "first_heading", "first_paragraph",
    "extract_headings", "extract_section", "prose_lines", "suggest_sections",
]

NAME_PATTERN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
VERSION_PATTERN = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\Z")
STRICT_FIELDS = frozenset({"name", "description", "license", "compatibility", "allowed-tools"})
_KEY = re.compile(r"[a-z][a-z0-9-]*")


class FormatError(ValueError):
    """A SKILL.md that does not follow the strict library format."""


def split_frontmatter(text: str) -> tuple[list[str] | None, str]:
    """Return (frontmatter lines or None, body). Accepts a BOM and CRLF."""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        return None, text
    for index in range(1, len(lines)):
        if lines[index].rstrip() in ("---", "..."):
            return lines[1:index], "\n".join(lines[index + 1:])
    return None, text


# -- strict ---------------------------------------------------------------

def _strict_scalar(raw: str) -> str:
    raw = raw.strip()
    if raw.startswith('"'):
        try:
            value = json.loads(raw)
        except ValueError as error:
            raise FormatError("invalid double-quoted scalar") from error
        if not isinstance(value, str):
            raise FormatError("expected a string scalar")
        return value
    if raw.startswith("'"):
        if len(raw) < 2 or not raw.endswith("'") or "'" in raw[1:-1].replace("''", ""):
            raise FormatError("invalid single-quoted scalar")
        return raw[1:-1].replace("''", "'")
    if not raw or raw[0] in "[{&*!|>" or ": " in raw or " #" in raw:
        raise FormatError("use a quoted, single-line string scalar")
    return raw


def parse_strict(text: str) -> tuple[dict[str, str], dict[str, str], str]:
    """Parse a library SKILL.md into (fields, metadata, body) or raise FormatError."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        raise FormatError("SKILL.md must start with --- frontmatter")
    try:
        end = lines.index("---", 1)
    except ValueError as error:
        raise FormatError("SKILL.md frontmatter is not closed") from error
    fields: dict[str, str] = {}
    metadata: dict[str, str] = {}
    in_metadata = metadata_seen = False
    for line in lines[1:end]:
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, separator, raw = line.partition(":")
        if not separator or not _KEY.fullmatch(key.strip()):
            raise FormatError("expected a scalar frontmatter field")
        if key == "metadata" and not raw.strip():
            if metadata_seen:
                raise FormatError("duplicate metadata mapping")
            metadata_seen = in_metadata = True
            continue
        if key.startswith("  ") and not key.startswith("   ") and in_metadata:
            target, key = metadata, key.strip()
        elif key == key.strip():
            target, in_metadata = fields, False
            if key not in STRICT_FIELDS:
                raise FormatError(f"unsupported frontmatter field: {key}")
        else:
            raise FormatError("metadata entries must use exactly two spaces")
        if key in target:
            raise FormatError(f"duplicate frontmatter field: {key}")
        target[key] = _strict_scalar(raw)
    body = "\n".join(lines[end + 1:]).strip()
    name, description = fields.get("name", ""), fields.get("description", "")
    if not NAME_PATTERN.fullmatch(name) or len(name) > 64:
        raise FormatError("name must be a lowercase hyphenated slug of 1..64 characters")
    if not description.strip() or len(description) > 1024:
        raise FormatError("description must contain 1..1024 characters")
    if not VERSION_PATTERN.fullmatch(metadata.get("version", "")):
        raise FormatError("metadata.version must be a numeric major.minor.patch version")
    if not body:
        raise FormatError("SKILL.md must contain instructions and knowledge")
    return fields, metadata, body


# -- lenient --------------------------------------------------------------

def _lenient_scalar(raw: str) -> Any:
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] == '"':
        try:
            value = json.loads(raw)
            return value if isinstance(value, str) else str(value)
        except ValueError:
            return raw.strip('"')
    if raw[0] == "'" and raw.endswith("'") and len(raw) >= 2:
        return raw[1:-1].replace("''", "'")
    if raw[0] == "[" and raw.endswith("]"):
        return [part for part in (_lenient_scalar(p) for p in _split_flow(raw[1:-1])) if part != ""]
    if " #" in raw:
        raw = raw.split(" #", 1)[0].rstrip()
    return raw


def _split_flow(inner: str) -> list[str]:
    parts, current, quote = [], [], None
    for char in inner:
        if quote:
            current.append(char)
            if char == quote:
                quote = None
        elif char in "\"'":
            quote = char
            current.append(char)
        elif char == ",":
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
    parts.append("".join(current))
    return [part.strip() for part in parts if part.strip()]


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _block_scalar(style: str, lines: list[str], start: int, parent: int) -> tuple[str, int]:
    collected: list[str] = []
    index = start
    block_indent = None
    while index < len(lines):
        line = lines[index].replace("\t", "    ")
        if line.strip() and _indent(line) <= parent:
            break
        if line.strip() and block_indent is None:
            block_indent = _indent(line)
        collected.append(line[block_indent:] if block_indent and line.strip() else line.strip())
        index += 1
    while collected and not collected[-1]:
        collected.pop()
    if style.startswith("|"):
        return "\n".join(collected), index
    paragraphs, current = [], []
    for line in collected:
        if line:
            current.append(line.strip())
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return "\n".join(paragraphs), index


def _parse_mapping(lines: list[str], start: int, indent: int) -> tuple[dict[str, Any], int]:
    result: dict[str, Any] = {}
    index = start
    while index < len(lines):
        line = lines[index].replace("\t", "    ")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            index += 1
            continue
        current = _indent(line)
        if current < indent:
            break
        if current > indent or stripped.startswith("- ") or stripped == "-":
            index += 1  # stray line we cannot place; skip it
            continue
        key, separator, raw = stripped.partition(":")
        if not separator or (raw and not raw.startswith((" ", "\t"))):
            index += 1
            continue
        key = key.strip().strip("\"'")
        raw = raw.strip()
        index += 1
        if raw in ("|", "|-", "|+", ">", ">-", ">+"):
            value, index = _block_scalar(raw, lines, index, current)
        elif raw:
            value = _lenient_scalar(raw)
        else:
            value, index = _parse_nested(lines, index, current)
        if key and key not in result:
            result[key] = value
    return result, index


def _parse_nested(lines: list[str], start: int, parent: int) -> tuple[Any, int]:
    index = start
    while index < len(lines) and not lines[index].strip():
        index += 1
    if index >= len(lines):
        return "", index
    line = lines[index].replace("\t", "    ")
    child = _indent(line)
    if child <= parent and not line.strip().startswith("- "):
        return "", start
    if line.strip().startswith("- ") or line.strip() == "-":
        items: list[Any] = []
        while index < len(lines):
            entry = lines[index].replace("\t", "    ")
            if not entry.strip():
                index += 1
                continue
            if _indent(entry) != child or not entry.strip().startswith("-"):
                break
            items.append(_lenient_scalar(entry.strip()[1:]))
            index += 1
        return items, index
    return _parse_mapping(lines, index, child)


def parse_lenient(text: str) -> tuple[dict[str, Any], str]:
    """Best-effort (frontmatter mapping, body); never raises on content."""
    header, body = split_frontmatter(text)
    if header is None:
        return {}, body
    try:
        data, _ = _parse_mapping(header, 0, min((_indent(l) for l in header if l.strip()), default=0))
    except RecursionError:  # pragma: no cover - pathological nesting
        data = {}
    return data, body


def skill_parts(text: str) -> tuple[dict[str, Any], str]:
    """A SKILL.md as a reader needs it: its metadata as one flat mapping, and the text without that header.

    The header is on average 30 % of a skill. It is there for the search and for reviews; who opens a skill has
    already chosen it by its name and description. A file that is nothing but a header stays as it is."""
    meta, body = parse_lenient(text)
    nested = meta.get("metadata") if isinstance(meta.get("metadata"), dict) else {}
    return {**meta, **nested}, body.strip("\r\n") if body.strip() else text


_ANY_FENCE = re.compile(r"^\s*(?:(?:>|[-*+]|\d{1,9}[.)])\s+)*(`{3,}|~{3,})(.*)$")


def prose_lines(lines: Iterable[str], start: int = 1) -> Iterator[tuple[int, str]]:
    """(line number, line) for every line outside fenced code blocks; the fence lines are left out too.

    As in CommonMark a block ends only at a fence of the same character that is at least as long as the one that
    opened it, so a ```` block may show a ``` block. Fences in list items and quotes count at any indentation."""
    fence = ""
    for number, line in enumerate(lines, start):
        match = _ANY_FENCE.match(line)
        if fence:
            if match and match.group(1).startswith(fence) and not match.group(2).strip():
                fence = ""
        elif match and (match.group(1)[0] == "~" or "`" not in match.group(2)):
            fence = match.group(1)
        else:
            yield number, line


def first_heading(body: str) -> str | None:
    for _, line in prose_lines(body.splitlines()):
        if line.startswith("# "):
            return line[2:].strip() or None
    return None


def first_paragraph(body: str, limit: int = 300) -> str:
    """The first prose paragraph (no heading, list, table, quote or fence)."""
    current: list[str] = []
    last = 0
    for number, line in prose_lines(body.splitlines()):
        stripped = line.strip()
        if current and number != last + 1:  # a code block lies in between
            break
        last = number
        if not stripped:
            if current:
                break
            continue
        if stripped[0] in "#|>-*" or re.match(r"\d+\.\s", stripped):
            if current:
                break
            continue
        current.append(stripped)
    text = " ".join(current)
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "\u2026"


_ATX_HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*))?$")
_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def _body_lines_with_offset(text: str) -> tuple[list[str], int]:
    """Return (body lines, 1-based line number of the first body line)."""
    if text.startswith("\ufeff"):
        text = text[1:]
    lines = text.splitlines()
    if lines and lines[0].rstrip() == "---":
        for idx in range(1, len(lines)):
            if lines[idx].rstrip() in ("---", "..."):
                return lines[idx + 1:], idx + 2
    return lines, 1


def body_start(text: str) -> int:
    """1-based line number of the first line after the frontmatter; 1 when there is none."""
    return _body_lines_with_offset(text)[1]


def _scan_headings(lines: list[str], start_line: int) -> list[dict[str, Any]]:
    headings: list[dict[str, Any]] = []
    fence_char = ""
    fence_len = 0
    for idx, line in enumerate(lines):
        if fence_char:
            stripped = line.lstrip(" ")
            lead = len(line) - len(stripped)
            if lead <= 3 and stripped.startswith(fence_char * fence_len):
                rest = stripped.lstrip(fence_char)
                if not rest.strip():
                    fence_char = ""
                    fence_len = 0
            continue
        fence_match = _FENCE_OPEN.match(line)
        if fence_match:
            marker, info = fence_match.group(1), fence_match.group(2)
            if marker[0] == "~" or "`" not in info:
                fence_char = marker[0]
                fence_len = len(marker)
                continue
        match = _ATX_HEADING.match(line)
        if not match:
            continue
        level = len(match.group(1))
        raw_title = (match.group(2) or "").strip()
        if raw_title:
            cleaned = re.sub(r"[ \t]+#+[ \t]*$", "", raw_title).strip()
            if not cleaned or set(cleaned) == {"#"}:
                continue
            headings.append({
                "level": level,
                "title": cleaned,
                "line": start_line + idx,
                "_body_index": idx,
            })
    return headings


def extract_headings(text: str) -> list[dict[str, Any]]:
    """Return Markdown ATX headings outside YAML frontmatter and fenced code blocks."""
    lines, start_line = _body_lines_with_offset(text)
    return [
        {"level": h["level"], "title": h["title"], "line": h["line"]}
        for h in _scan_headings(lines, start_line)
    ]


def extract_section(text: str, query: str) -> dict[str, Any] | None:
    """Return the first Markdown section matching query (exact case-insensitive, else substring)."""
    needle = query.strip().casefold()
    if not needle:
        return None
    lines, start_line = _body_lines_with_offset(text)
    headings = _scan_headings(lines, start_line)
    match_pos: int | None = None
    for i, heading in enumerate(headings):
        if heading["title"].casefold() == needle:
            match_pos = i
            break
    if match_pos is None:
        for i, heading in enumerate(headings):
            if needle in heading["title"].casefold():
                match_pos = i
                break
    if match_pos is None:
        return None
    target = headings[match_pos]
    start_idx = target["_body_index"]
    end_idx = len(lines)
    for later in headings[match_pos + 1:]:
        if later["level"] <= target["level"]:
            end_idx = later["_body_index"]
            break
    content = "\n".join(lines[start_idx:end_idx]).rstrip("\n")
    return {
        "level": target["level"],
        "title": target["title"],
        "line": target["line"],
        "content": content,
    }

def suggest_sections(
    query: str,
    headings: Sequence[str] | Sequence[dict[str, Any]],
    limit: int = 3,
) -> list[str]:
    """Return up to limit suggested section titles matching query.

    Uses difflib.get_close_matches first, then falls back to case-insensitive
    substring matches (query in heading or heading in query), always returning
    original heading titles without duplicates.
    """
    needle = query.strip().casefold()
    if not needle or limit <= 0:
        return []
    folded_to_title: dict[str, str] = {}
    folded_order: list[str] = []
    for item in headings:
        title = item["title"] if isinstance(item, dict) else str(item)
        folded = title.casefold()
        if folded and folded not in folded_to_title:
            folded_to_title[folded] = title
            folded_order.append(folded)
    if not folded_order:
        return []

    suggestions: list[str] = []
    seen: set[str] = set()
    for match in difflib.get_close_matches(needle, folded_order, n=limit, cutoff=0.5):
        if match not in seen:
            seen.add(match)
            suggestions.append(folded_to_title[match])
            if len(suggestions) >= limit:
                return suggestions

    for folded in folded_order:
        if folded in seen:
            continue
        if needle in folded or folded in needle:
            seen.add(folded)
            suggestions.append(folded_to_title[folded])
            if len(suggestions) >= limit:
                break
    return suggestions
