#!/usr/bin/env python3
"""Install Poneglyph and run its complete managed setup in one execution."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Sequence

_GITHUB_ARCHIVE = (
    "https://github.com/Foreseas/Poneglyph/archive/refs/heads/main.zip"
)


def _inside_virtual_environment() -> bool:
    return sys.prefix != getattr(sys, "base_prefix", sys.prefix)


def _source_checkout() -> Path | None:
    # This script lives in <repo>/tools/, so the checkout root is its parent's
    # parent. Confirm the layout before treating it as an installable checkout.
    root = Path(__file__).resolve().parent.parent
    if (root / "pyproject.toml").is_file() and (
        root / "src" / "poneglyph" / "skill_library"
    ).is_dir():
        return root
    return None


def _run(command: Sequence[str], *, label: str) -> int:
    print(f"{label}...", flush=True)
    try:
        completed = subprocess.run(list(command), check=False, shell=False)
    except OSError as error:
        print(f"{label} failed: {error}", file=sys.stderr)
        return 1
    if completed.returncode != 0:
        print(
            f"{label} failed with exit code {completed.returncode}.",
            file=sys.stderr,
        )
    return completed.returncode


def main(arguments: Sequence[str] | None = None) -> int:
    """Install or upgrade Poneglyph, then run its complete setup."""

    setup_arguments = list(sys.argv[1:] if arguments is None else arguments)
    checkout = _source_checkout()
    source: str | Path = checkout if checkout is not None else _GITHUB_ARCHIVE

    install_command = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--upgrade",
        # Force a clean reinstall so edits to the checkout always take effect.
        # pip otherwise treats an unchanged version number as "already
        # satisfied" and skips copying new files, leaving a stale install.
        "--force-reinstall",
        "--no-deps",
    ]
    if not _inside_virtual_environment():
        install_command.append("--user")
    install_command.append(str(source))

    status = _run(install_command, label="Installing Poneglyph")
    if status != 0:
        return status

    setup_command = [
        sys.executable,
        "-m",
        "poneglyph",
        "setup",
        *setup_arguments,
    ]
    return _run(setup_command, label="Configuring Poneglyph")


if __name__ == "__main__":
    raise SystemExit(main())
