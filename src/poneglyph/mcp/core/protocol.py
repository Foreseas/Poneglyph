"""Generic JSON-RPC 2.0 server over newline-delimited stdio."""

from __future__ import annotations

import json
import math
import sys
from typing import Any, Callable

from poneglyph.jsonutil import strict_json_loads

# JSON-RPC 2.0 standard error codes.
PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
MAX_MESSAGE_LENGTH = 1_048_576

MethodHandler = Callable[[dict[str, Any]], Any]


class RpcError(Exception):
    """Raised by a method handler to produce a JSON-RPC error response."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def error_response(message_id: Any, code: int, message: str) -> dict[str, Any]:
    return {
        "jsonrpc": "2.0",
        "id": message_id,
        "error": {"code": code, "message": message},
    }


def result_response(message_id: Any, result: Any) -> dict[str, Any]:
    return {"jsonrpc": "2.0", "id": message_id, "result": result}


def _valid_message_id(value: Any) -> bool:
    if value is None or isinstance(value, str):
        return True
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    return not isinstance(value, float) or math.isfinite(value)


class JsonRpcDispatcher:
    """Routes validated JSON-RPC request objects to registered handlers."""

    def __init__(self) -> None:
        self._methods: dict[str, MethodHandler] = {}

    def register(self, method: str, handler: MethodHandler) -> None:
        self._methods[method] = handler

    @property
    def methods(self) -> tuple[str, ...]:
        return tuple(self._methods)

    def handle(self, message: Any) -> dict[str, Any] | None:
        """Dispatch one parsed message. Returns ``None`` for notifications."""

        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return error_response(None, INVALID_REQUEST, "invalid JSON-RPC request")

        id_present = "id" in message
        message_id = message.get("id")
        if id_present and not _valid_message_id(message_id):
            return error_response(None, INVALID_REQUEST, "invalid JSON-RPC id")
        is_notification = not id_present

        method = message.get("method")
        if not isinstance(method, str) or not method:
            return error_response(
                message_id if id_present else None,
                INVALID_REQUEST,
                "method must be a non-empty string",
            )

        if "params" in message:
            params = message["params"]
            if not isinstance(params, dict):
                if is_notification:
                    return None
                return error_response(message_id, INVALID_PARAMS, "params must be an object")
        else:
            params = {}

        handler = self._methods.get(method)
        if handler is None:
            if is_notification:
                return None
            return error_response(
                message_id, METHOD_NOT_FOUND, f"unknown method: {method}"
            )

        try:
            result = handler(params)
        except RpcError as error:
            if is_notification:
                return None
            return error_response(message_id, error.code, error.message)
        except Exception as error:  # defensive: never break the stdio loop
            if is_notification:
                return None
            return error_response(
                message_id, INTERNAL_ERROR, f"internal error: {error}"
            )

        if is_notification:
            return None
        return result_response(message_id, result)


def serve(
    dispatcher: JsonRpcDispatcher,
    stdin: Any = None,
    stdout: Any = None,
) -> None:
    """Read bounded, strict newline-delimited JSON and write responses."""

    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout

    while True:
        # Allow exactly MAX_MESSAGE_LENGTH payload characters plus CRLF. If the
        # bounded read cannot reach a newline, reject once and terminate rather
        # than allocating or draining an attacker-controlled physical line.
        line = stdin.readline(MAX_MESSAGE_LENGTH + 2)
        if line == "":
            return
        if not line.endswith("\n"):
            message = (
                "message exceeds maximum length"
                if len(line) > MAX_MESSAGE_LENGTH
                else "parse error"
            )
            write_message(stdout, error_response(None, PARSE_ERROR, message))
            return

        line = line[:-1]
        if line.endswith("\r"):
            line = line[:-1]
        if len(line) > MAX_MESSAGE_LENGTH:
            write_message(
                stdout,
                error_response(None, PARSE_ERROR, "message exceeds maximum length"),
            )
            return
        if not line.strip():
            continue
        try:
            if not line.isascii():
                line.encode("utf-8")  # undecodable input bytes fail this line only
            message = strict_json_loads(line)
        except (TypeError, ValueError):
            write_message(stdout, error_response(None, PARSE_ERROR, "parse error"))
            continue
        response = dispatcher.handle(message)
        if response is not None:
            write_message(stdout, response)


def write_message(stdout: Any, payload: dict[str, Any]) -> None:
    text = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        # a lone surrogate (for example in a request id) is only writable as a JSON escape
        text = json.dumps(payload, ensure_ascii=True, allow_nan=False)
    stdout.write(text + "\n")
    stdout.flush()
