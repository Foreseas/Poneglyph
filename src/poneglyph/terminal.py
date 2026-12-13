"""Escape untrusted text before it reaches an interactive terminal.

This module has no Poneglyph imports so the CLI and the setup code can both
use it without import cycles.
"""

from __future__ import annotations

import unicodedata
from typing import Any

# Cc: C0/C1 controls and DEL; Cf: format characters (bidi overrides and
# isolates, zero-width characters, BOM, soft hyphen, tag characters);
# Cs: lone surrogates (for example undecodable file names), which cannot be
# encoded for output; Zl/Zp: U+2028 LINE SEPARATOR, U+2029 PARAGRAPH SEPARATOR.
_ESCAPED_CATEGORIES = frozenset({"Cc", "Cf", "Cs", "Zl", "Zp"})
# U+200D ZERO WIDTH JOINER (Cf) is kept so emoji sequences such as
# U+1F468 U+200D U+1F4BB render intact. Variation selectors are category Mn
# and are never escaped. U+200C ZERO WIDTH NON-JOINER stays escaped.
_KEPT_FORMAT_CHARACTERS = frozenset({"\u200d"})


def _needs_escape(char: str) -> bool:
    return (
        char not in _KEPT_FORMAT_CHARACTERS
        and unicodedata.category(char) in _ESCAPED_CATEGORIES
    )


def _escape_char(char: str) -> str:
    code = ord(char)
    if code <= 0xFF:
        return f"\\x{code:02x}"
    if code <= 0xFFFF:
        return f"\\u{code:04x}"
    return f"\\U{code:08x}"


def escape_terminal(text: str, *, keep_layout: bool = False) -> str:
    r"""Return ``text`` with control, format and separator characters escaped.

    Characters in the Unicode categories Cc, Cf, Cs, Zl and Zp become ``\xNN``,
    ``\uNNNN`` or ``\UNNNNNNNN``, so names and paths from foreign skill roots
    cannot inject ANSI sequences or reorder what the terminal shows. The zero
    width joiner (U+200D) is kept so emoji sequences stay intact; variation
    selectors are not format characters and pass through unchanged. Known
    limitation: tag characters (U+E0000..U+E007F) are always escaped, also in
    subdivision flags such as England (U+1F3F4 followed by tag characters),
    which then display as the black flag plus escapes. With
    ``keep_layout`` (multi-line documents) LF, CRLF as a unit and TAB are kept;
    a lone CR is still escaped.

    The escaping is for display only and is not reversible: backslashes are
    left alone so Windows paths stay readable, which means a name that
    literally contains the four characters ``\x1b`` looks the same as one that
    contains a real ESC character.
    """
    out: list[str] = []
    index, length = 0, len(text)
    while index < length:
        char = text[index]
        if keep_layout:
            if char in "\n\t":
                out.append(char)
                index += 1
                continue
            if char == "\r" and index + 1 < length and text[index + 1] == "\n":
                out.append("\r\n")
                index += 2
                continue
        out.append(_escape_char(char) if _needs_escape(char) else char)
        index += 1
    return "".join(out)


def escape_json_text(text: str) -> str:
    r"""Escape remaining control and format characters in serialized JSON.

    ``json.dumps(..., ensure_ascii=False)`` already escapes U+0000..U+001F but
    leaves DEL, C1 controls, Cf characters, lone surrogates and U+2028/U+2029
    raw. Outside of
    strings the serializer only emits ASCII punctuation, spaces and structural
    LF, so replacing every other such character with a JSON ``\uXXXX`` escape
    (a surrogate pair above U+FFFF) keeps the document valid and decodes to the
    same value.
    """
    out: list[str] = []
    for char in text:
        if char == "\n" or not _needs_escape(char):
            out.append(char)
            continue
        code = ord(char)
        if code > 0xFFFF:
            code -= 0x10000
            out.append(f"\\u{0xD800 + (code >> 10):04x}\\u{0xDC00 + (code & 0x3FF):04x}")
        else:
            out.append(f"\\u{code:04x}")
    return "".join(out)


def is_terminal(stream: Any) -> bool:
    """True when ``stream`` is an interactive terminal; False when unknown."""
    isatty = getattr(stream, "isatty", None)
    if isatty is None:
        return False
    try:
        return bool(isatty())
    except (ValueError, OSError):
        return False
