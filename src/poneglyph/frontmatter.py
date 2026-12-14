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

import json
import re
from typing import Any

__all__ = [
    "FormatError", "NAME_PATTERN", "VERSION_PATTERN", "split_frontmatter",
    "parse_strict", "parse_lenient", "first_heading", "first_paragraph",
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


def first_heading(body: str) -> str | None:
    in_fence = False
    for line in body.splitlines():
        if line.lstrip().startswith(("~~~", "\u0060\u0060\u0060")):
            in_fence = not in_fence
            continue
        if not in_fence and line.startswith("# "):
            return line[2:].strip() or None
    return None


def first_paragraph(body: str, limit: int = 300) -> str:
    """The first prose paragraph (no heading, list, table, quote or fence)."""
    in_fence = False
    current: list[str] = []
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith(("~~~", "\u0060\u0060\u0060")):
            in_fence = not in_fence
            if current:
                break
            continue
        if in_fence:
            continue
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
