"""Create a new skill package with a valid SKILL.md skeleton.

The generated file follows the strict library format (see docs/library-format.md):
UTF-8 without a BOM, LF line endings, name equal to the folder id, and a body
that is not empty. Placeholder text is meant to be replaced by the author.
"""

from __future__ import annotations

import json
from pathlib import Path

from poneglyph.frontmatter import NAME_PATTERN

__all__ = ["ScaffoldError", "create_skill", "skill_markdown", "validate_skill_id"]

PLACEHOLDER_MARK = "PLACEHOLDER:"  # starts every text the author must replace; lint reports it as placeholder-left
DEFAULT_DESCRIPTION = (
    "PLACEHOLDER: describe when to use this skill, in one sentence of at least twenty characters."
)
PLACEHOLDER_TAGS = "placeholder-tag"
PLACEHOLDER_EXAMPLE_TASK = "PLACEHOLDER: one representative request that should load this skill."
MAX_ID_LENGTH = 64
MAX_DESCRIPTION = 1024


class ScaffoldError(ValueError):
    """A caller mistake while scaffolding a skill package; the text is caller-facing."""


def validate_skill_id(skill_id: str) -> str:
    """Return skill_id if it is a library skill id, otherwise raise ScaffoldError."""
    if not isinstance(skill_id, str) or not NAME_PATTERN.fullmatch(skill_id) or len(skill_id) > MAX_ID_LENGTH:
        raise ScaffoldError(
            "skill id must be a lowercase hyphenated slug of 1..64 characters "
            f"(got {skill_id!r})"
        )
    return skill_id


def _scalar(value: str) -> str:
    """Quote a single-line scalar so the strict frontmatter parser accepts it."""
    if (
        not value
        or value != value.strip()
        or value[0] in "[{&*!|>\"'"
        or ": " in value
        or " #" in value
        or "\n" in value
        or "\r" in value
    ):
        return json.dumps(value, ensure_ascii=False)
    return value


def _title(skill_id: str) -> str:
    return skill_id.replace("-", " ").capitalize()


def _existing_resources(package: Path) -> list[str]:
    """Supporting files already in the package, as POSIX paths relative to it."""
    if not package.is_dir():
        return []
    found: list[str] = []
    for path in sorted(package.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(package).as_posix()
        if relative != "SKILL.md":
            found.append(relative)
    return found


def skill_markdown(
    skill_id: str,
    description: str | None = None,
    resources: list[str] | None = None,
) -> str:
    """Return the SKILL.md text for a new package."""
    validate_skill_id(skill_id)
    text = DEFAULT_DESCRIPTION if description is None else description
    if not isinstance(text, str) or not text.strip():
        raise ScaffoldError("description must contain 1..1024 characters")
    if "\n" in text or "\r" in text:
        raise ScaffoldError("description must be a single-line string")
    if len(text) > MAX_DESCRIPTION:
        raise ScaffoldError("description must contain 1..1024 characters")
    title = _title(skill_id)
    lines = [
        "---",
        f"name: {skill_id}",
        f"description: {_scalar(text)}",
        "metadata:",
        '  version: "1.0.0"',
        f"  tags: {_scalar(PLACEHOLDER_TAGS)}",
        f"  example-task: {_scalar(PLACEHOLDER_EXAMPLE_TASK)}",
    ]
    if resources:
        lines.append(f"  resources: {_scalar(', '.join(resources))}")
    lines.extend([
        "---",
        "",
        f"# {title}",
        "",
        "PLACEHOLDER: replace this body with the instructions and knowledge for the task.",
        "",
        "## When to use",
        "",
        "PLACEHOLDER: say when this skill applies.",
        "",
        "## Steps",
        "",
        "PLACEHOLDER: list the steps, checks and completion criteria.",
        "",
    ])
    return "\n".join(lines)


def create_skill(
    skill_id: str,
    directory: Path | str | None = None,
    description: str | None = None,
    force: bool = False,
) -> Path:
    """Create ``<directory>/<skill_id>/SKILL.md`` and return the SKILL.md path.

    ``directory`` defaults to the current working directory. An existing package
    folder or SKILL.md is refused unless ``force`` is true. ``force`` rewrites
    only SKILL.md and never deletes other files.
    """
    validate_skill_id(skill_id)
    root = Path.cwd() if directory is None else Path(directory).expanduser()
    if root.exists() and not root.is_dir():
        raise ScaffoldError(f"not a directory: {root}")
    package = root / skill_id
    skill_md = package / "SKILL.md"
    if package.exists() and not package.is_dir():
        raise ScaffoldError(f"refusing to overwrite existing path: {package}")
    if not force and (package.exists() or skill_md.exists()):
        raise ScaffoldError(
            f"refusing to overwrite existing skill package: {package} (pass --force to replace SKILL.md)"
        )
    try:
        root.mkdir(parents=True, exist_ok=True)
        package.mkdir(parents=True, exist_ok=True)
        content = skill_markdown(skill_id, description, resources=_existing_resources(package))
        skill_md.write_bytes(content.encode("utf-8"))
    except OSError as error:
        raise ScaffoldError(f"cannot write {skill_md}: {error}") from error
    return skill_md
