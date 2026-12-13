"""Reusable MCP framework shared by every server.

Contains the JSON-RPC transport, the generic MCP server mechanics, and stdio
hardening. This package is domain-agnostic: capabilities are supplied by the host server.
"""

from poneglyph.mcp.core.protocol import (
    JsonRpcDispatcher,
    RpcError,
    error_response,
    result_response,
    serve,
)
from poneglyph.mcp.core.server import McpServer, Tool, ToolError, ToolOutcome
from poneglyph.mcp.core.stdio import force_utf8_stdio

__all__ = [
    "JsonRpcDispatcher",
    "RpcError",
    "error_response",
    "result_response",
    "serve",
    "McpServer",
    "Tool",
    "ToolError",
    "ToolOutcome",
    "force_utf8_stdio",
]
