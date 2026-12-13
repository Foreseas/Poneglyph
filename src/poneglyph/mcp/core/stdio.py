"""stdio hardening shared by MCP server entry points."""

from __future__ import annotations

import sys


def force_utf8_stdio() -> None:
    """Ensure the real stdin/stdout streams use UTF-8 and stdout ends lines with a plain LF.

    MCP stdio is UTF-8, but on Windows Python may open the console streams with
    the locale codepage (e.g. cp1252). Content outside that codepage would then
    raise UnicodeEncodeError mid-stream and break the transport. Text-mode stdout
    on Windows also turns every "\\n" into "\\r\\n", so the bytes on the wire would
    differ from every other platform; newline="\\n" switches that translation off.
    Reconfiguring is a no-op for streams that do not support it (e.g. StringIO in tests).
    """

    for stream, options in ((sys.stdin, {"errors": "surrogateescape"}), (sys.stdout, {"newline": "\n"})):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            try:
                reconfigure(encoding="utf-8", **options)
            except (ValueError, OSError):
                pass
