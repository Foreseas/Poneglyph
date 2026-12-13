"""Strict JSON decoding shared by CLI, source, and protocol boundaries."""

from __future__ import annotations

import json
from typing import Any

MAX_JSON_NESTING_DEPTH = 64


class DuplicateJsonKeyError(ValueError):
    """Raised when a JSON object repeats a member name."""


def _reject_duplicate_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise DuplicateJsonKeyError(f"duplicate JSON object name: {key}")
        result[key] = value
    return result


def _reject_nonstandard_number(value: str) -> None:
    raise ValueError(f"non-standard JSON number is not allowed: {value}")


def _decoded_text(value: str | bytes | bytearray) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, (bytes, bytearray)):
        raw = bytes(value)
        return raw.decode(json.detect_encoding(raw), errors="surrogatepass")
    raise TypeError(
        "the JSON object must be str, bytes or bytearray, "
        f"not {value.__class__.__name__}"
    )


def _reject_excessive_nesting(value: str) -> None:
    """Bound object/array depth without interpreting delimiters in strings."""

    depth = 0
    in_string = False
    escaped = False
    for character in value:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character in "[{":
            depth += 1
            if depth > MAX_JSON_NESTING_DEPTH:
                raise ValueError(
                    "JSON object/array nesting exceeds the maximum depth "
                    f"of {MAX_JSON_NESTING_DEPTH}"
                )
        elif character in "]}" and depth:
            depth -= 1


def strict_json_loads(value: str | bytes | bytearray) -> Any:
    """Decode strict JSON with bounded depth, unique names, and finite numbers."""

    text = _decoded_text(value)
    _reject_excessive_nesting(text)
    try:
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicate_object,
            parse_constant=_reject_nonstandard_number,
        )
    except RecursionError as error:
        raise ValueError(
            "JSON object/array nesting exceeds the safe decoding limit"
        ) from error
