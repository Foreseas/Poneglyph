"""Generic MCP server mechanics built on the JSON-RPC transport.

This layer implements the MCP handshake and tool protocol (``initialize``,
``tools/list``, ``tools/call``, ``ping``) without knowing anything about a
concrete capability. Capabilities are supplied as :class:`Tool` objects, so this
class is reusable for any MCP server under :mod:`mcps`.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from poneglyph.mcp.core.protocol import (
    INVALID_PARAMS,
    JsonRpcDispatcher,
    RpcError,
    serve,
)

PROTOCOL_VERSION = "2024-11-05"

ToolHandler = Callable[[dict[str, Any]], Any]


class ToolError(RuntimeError):
    """Raised by a tool handler to report a caller-facing failure.

    Unlike :class:`~poneglyph.mcp.core.protocol.RpcError`, this does not produce a
    protocol-level error; it is surfaced as a tool result with ``isError`` set.
    """


@dataclass(frozen=True)
class ToolOutcome:
    """Structured tool payload with an explicit MCP error classification."""

    payload: Any
    is_error: bool = False


@dataclass(frozen=True)
class Tool:
    """A single MCP tool: metadata plus a handler over its arguments."""

    name: str
    description: str
    input_schema: dict[str, Any]
    handler: ToolHandler
    annotations: dict[str, Any] | None = None  # MCP hints on what a call does, such as readOnlyHint


class McpServer:
    """Exposes a set of :class:`Tool` objects over MCP."""

    def __init__(
        self,
        name: str,
        version: str,
        tools: Sequence[Tool],
        instructions: str | None = None,
    ):
        self.name = name
        self.version = version
        self.instructions = instructions
        self._tools: dict[str, Tool] = {tool.name: tool for tool in tools}
        self.dispatcher = JsonRpcDispatcher()
        self._register_methods()

    # -- registration ----------------------------------------------------
    def _register_methods(self) -> None:
        self.dispatcher.register("initialize", self._initialize)
        self.dispatcher.register("notifications/initialized", lambda params: None)
        self.dispatcher.register("ping", lambda params: {})
        self.dispatcher.register("tools/list", self._tools_list)
        self.dispatcher.register("tools/call", self._tools_call)

    # -- test/convenience passthrough ------------------------------------
    def handle(self, message: Any) -> dict[str, Any] | None:
        return self.dispatcher.handle(message)

    # -- MCP methods -----------------------------------------------------
    def _initialize(self, params: dict[str, Any]) -> Any:
        requested = params.get("protocolVersion")
        if not isinstance(requested, str) or not requested.strip():
            raise RpcError(
                INVALID_PARAMS,
                "'protocolVersion' must be a non-empty string",
            )
        capabilities = params.get("capabilities")
        client_info = params.get("clientInfo")
        if not isinstance(capabilities, dict):
            raise RpcError(INVALID_PARAMS, "'capabilities' must be an object")
        if not isinstance(client_info, dict):
            raise RpcError(INVALID_PARAMS, "'clientInfo' must be an object")
        for field in ("name", "version"):
            value = client_info.get(field)
            if not isinstance(value, str) or not value.strip():
                raise RpcError(
                    INVALID_PARAMS,
                    f"'clientInfo.{field}' must be a non-empty string",
                )
        # MCP version negotiation requires a server to answer with a version it
        # actually supports rather than echoing an arbitrary client value.
        protocol = requested if requested == PROTOCOL_VERSION else PROTOCOL_VERSION
        result = {
            "protocolVersion": protocol,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": self.name, "version": self.version},
        }
        if self.instructions is not None:
            result["instructions"] = self.instructions
        return result

    def _tools_list(self, params: dict[str, Any]) -> Any:
        if "cursor" in params and not isinstance(params["cursor"], str):
            raise RpcError(INVALID_PARAMS, "'cursor' must be a string")
        return {
            "tools": [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "inputSchema": tool.input_schema,
                    **({"annotations": tool.annotations} if tool.annotations else {}),
                }
                for tool in self._tools.values()
            ]
        }

    def _tools_call(self, params: dict[str, Any]) -> Any:
        name = params.get("name")
        if not isinstance(name, str) or not name:
            raise RpcError(INVALID_PARAMS, "'name' must be a non-empty string")
        if "arguments" in params:
            arguments = params["arguments"]
            if not isinstance(arguments, dict):
                raise RpcError(INVALID_PARAMS, "'arguments' must be an object")
        else:
            arguments = {}
        tool = self._tools.get(name)
        if tool is None:
            raise RpcError(INVALID_PARAMS, f"unknown tool: {name}")

        try:
            payload = tool.handler(arguments)
        except ToolError as error:
            return _tool_result(str(error), is_error=True)
        except Exception as error:  # defensive: report, do not crash
            return _tool_result(
                f"internal error running {name}: {error}", is_error=True
            )
        is_error = False
        if isinstance(payload, ToolOutcome):
            is_error = payload.is_error
            payload = payload.payload
        text = json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False)
        return _tool_result(text, is_error=is_error)

    # -- runtime ---------------------------------------------------------
    def run(self, stdin: Any = None, stdout: Any = None) -> None:
        serve(self.dispatcher, stdin, stdout)


def _tool_result(text: str, *, is_error: bool) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}], "isError": is_error}
