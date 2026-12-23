"""Shared GitHub Actions workflow command annotation formatting."""

from __future__ import annotations


def escape_github_property(value: str) -> str:
    """Percent-escape a GitHub Actions workflow command property value."""
    return (
        value.replace("%", "%25")
        .replace("\r", "%0D")
        .replace("\n", "%0A")
        .replace(":", "%3A")
        .replace(",", "%2C")
    )


def escape_github_data(value: str) -> str:
    """Percent-escape a GitHub Actions workflow command message body."""
    return value.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")


def format_github_annotation(
    level: str,
    message: str,
    *,
    title: str | None = None,
    file: str | None = None,
    line: int | None = None,
) -> str:
    """Format one GitHub Actions workflow command annotation line."""
    props: list[str] = []
    if file:
        props.append(f"file={escape_github_property(file)}")
    if isinstance(line, int) and line > 0:
        props.append(f"line={line}")
    if title:
        props.append(f"title={escape_github_property(title)}")
    header = f"::{level} {','.join(props)}::" if props else f"::{level}::"
    return f"{header}{escape_github_data(message)}"
