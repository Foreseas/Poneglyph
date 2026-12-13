"""Isolated bootstrap for the setup-managed Poneglyph MCP launch."""

from __future__ import annotations

import sys
from pathlib import Path

_PACKAGE_PARENT = str(Path(__file__).resolve(strict=True).parent.parent)
sys.path.insert(0, _PACKAGE_PARENT)

from poneglyph.mcp.__main__ import main


if __name__ == "__main__":
    raise SystemExit(main())
