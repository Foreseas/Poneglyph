"""Direct tests for JSON-RPC protocol helpers, dispatch, and stdio serving."""

from __future__ import annotations

import io
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from poneglyph.mcp.core.protocol import (  # noqa: E402
    INTERNAL_ERROR,
    INVALID_PARAMS,
    INVALID_REQUEST,
    METHOD_NOT_FOUND,
    PARSE_ERROR,
    JsonRpcDispatcher,
    RpcError,
    _valid_message_id,
    error_response,
    result_response,
    serve,
    write_message,
)


class FlushRecorder(io.StringIO):
    def __init__(self) -> None:
        super().__init__()
        self.flush_count = 0

    def flush(self) -> None:
        self.flush_count += 1
        super().flush()


def _echo(params: dict) -> dict:
    return params


def _raise_rpc_error(params: dict) -> None:
    raise RpcError(-32000, "handler rejected the call")


def _raise_unexpected(params: dict) -> None:
    raise RuntimeError("unexpected failure")


class RpcErrorTests(unittest.TestCase):
    def test_code_and_message_attributes(self) -> None:
        error = RpcError(INVALID_PARAMS, "params must be an object")
        self.assertEqual(error.code, INVALID_PARAMS)
        self.assertEqual(error.message, "params must be an object")
        self.assertEqual(str(error), "params must be an object")
        self.assertEqual(error.args, ("params must be an object",))
        self.assertIsInstance(error, Exception)


class ResponseShapeTests(unittest.TestCase):
    def test_error_response_jsonrpc_shape(self) -> None:
        cases = {
            "integer id": (7, INVALID_REQUEST, "invalid JSON-RPC request"),
            "string id": ("req-1", METHOD_NOT_FOUND, "unknown method: ping"),
            "null id": (None, PARSE_ERROR, "parse error"),
        }
        for label, (message_id, code, message) in cases.items():
            with self.subTest(case=label):
                payload = error_response(message_id, code, message)
                self.assertEqual(
                    payload,
                    {
                        "jsonrpc": "2.0",
                        "id": message_id,
                        "error": {"code": code, "message": message},
                    },
                )
                self.assertEqual(set(payload), {"jsonrpc", "id", "error"})
                self.assertEqual(set(payload["error"]), {"code", "message"})
                self.assertNotIn("result", payload)

    def test_result_response_jsonrpc_shape(self) -> None:
        cases = {
            "object result": (1, {"ok": True}),
            "null result": ("abc", None),
            "list result": (None, [1, 2]),
        }
        for label, (message_id, result) in cases.items():
            with self.subTest(case=label):
                payload = result_response(message_id, result)
                self.assertEqual(
                    payload,
                    {"jsonrpc": "2.0", "id": message_id, "result": result},
                )
                self.assertEqual(set(payload), {"jsonrpc", "id", "result"})
                self.assertNotIn("error", payload)


class ValidMessageIdTests(unittest.TestCase):
    def test_accepted_ids_match_implementation(self) -> None:
        # The helper accepts None, strings, ints, and finite floats.
        cases = {
            "none": None,
            "empty string": "",
            "string": "req-1",
            "zero": 0,
            "positive int": 42,
            "negative int": -3,
            "integral float": 1.0,
            "fractional float": 1.5,
            "negative float": -0.25,
        }
        for label, value in cases.items():
            with self.subTest(case=label):
                self.assertTrue(_valid_message_id(value))

    def test_rejected_ids_match_implementation(self) -> None:
        cases = {
            "true": True,
            "false": False,
            "positive infinity": math.inf,
            "negative infinity": -math.inf,
            "nan": math.nan,
            "dict": {"id": 1},
            "list": [1],
            "tuple": (1,),
            "bytes": b"1",
        }
        for label, value in cases.items():
            with self.subTest(case=label):
                self.assertFalse(_valid_message_id(value))


class JsonRpcDispatcherTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dispatcher = JsonRpcDispatcher()
        self.dispatcher.register("echo", _echo)

    def test_register_and_methods_preserve_insertion_order(self) -> None:
        self.assertEqual(self.dispatcher.methods, ("echo",))
        self.dispatcher.register("ping", lambda params: "pong")
        self.dispatcher.register("sum", lambda params: params.get("n", 0))
        self.assertEqual(self.dispatcher.methods, ("echo", "ping", "sum"))
        self.assertIsInstance(self.dispatcher.methods, tuple)

    def test_duplicate_registration_replaces_handler(self) -> None:
        self.dispatcher.register("echo", lambda params: {"replaced": True})
        self.assertEqual(self.dispatcher.methods, ("echo",))
        response = self.dispatcher.handle(
            {"jsonrpc": "2.0", "id": 1, "method": "echo", "params": {"a": 1}}
        )
        self.assertEqual(response, result_response(1, {"replaced": True}))

    def test_valid_request_returns_handler_result(self) -> None:
        response = self.dispatcher.handle(
            {"jsonrpc": "2.0", "id": "abc", "method": "echo", "params": {"q": "x"}}
        )
        self.assertEqual(response, result_response("abc", {"q": "x"}))

    def test_missing_params_defaults_to_empty_object(self) -> None:
        response = self.dispatcher.handle(
            {"jsonrpc": "2.0", "id": 1, "method": "echo"}
        )
        self.assertEqual(response, result_response(1, {}))

    def test_null_id_is_a_request_not_a_notification(self) -> None:
        response = self.dispatcher.handle(
            {"jsonrpc": "2.0", "id": None, "method": "echo", "params": {"n": 1}}
        )
        self.assertEqual(response, result_response(None, {"n": 1}))

    def test_finite_float_id_is_accepted(self) -> None:
        response = self.dispatcher.handle(
            {"jsonrpc": "2.0", "id": 1.5, "method": "echo", "params": {}}
        )
        self.assertEqual(response, result_response(1.5, {}))

    def test_notification_without_id_returns_none(self) -> None:
        cases = {
            "known method": {"jsonrpc": "2.0", "method": "echo", "params": {"a": 1}},
            "unknown method": {"jsonrpc": "2.0", "method": "missing"},
            "invalid params": {"jsonrpc": "2.0", "method": "echo", "params": []},
        }
        for label, message in cases.items():
            with self.subTest(case=label):
                self.assertIsNone(self.dispatcher.handle(message))

    def test_unknown_method_is_method_not_found(self) -> None:
        response = self.dispatcher.handle(
            {"jsonrpc": "2.0", "id": 9, "method": "missing"}
        )
        self.assertEqual(
            response,
            error_response(9, METHOD_NOT_FOUND, "unknown method: missing"),
        )

    def test_invalid_params_are_rejected(self) -> None:
        cases = {
            "list": [],
            "null": None,
            "string": "query",
            "number": 1,
        }
        for label, params in cases.items():
            with self.subTest(case=label):
                response = self.dispatcher.handle(
                    {
                        "jsonrpc": "2.0",
                        "id": 3,
                        "method": "echo",
                        "params": params,
                    }
                )
                self.assertEqual(
                    response,
                    error_response(3, INVALID_PARAMS, "params must be an object"),
                )

    def test_handler_rpc_error_becomes_error_response(self) -> None:
        self.dispatcher.register("fail", _raise_rpc_error)
        response = self.dispatcher.handle(
            {"jsonrpc": "2.0", "id": 4, "method": "fail"}
        )
        self.assertEqual(
            response,
            error_response(4, -32000, "handler rejected the call"),
        )

    def test_handler_unexpected_exception_is_internal_error(self) -> None:
        self.dispatcher.register("crash", _raise_unexpected)
        response = self.dispatcher.handle(
            {"jsonrpc": "2.0", "id": 5, "method": "crash"}
        )
        self.assertEqual(
            response,
            error_response(5, INTERNAL_ERROR, "internal error: unexpected failure"),
        )

    def test_notification_handler_errors_return_none(self) -> None:
        self.dispatcher.register("fail", _raise_rpc_error)
        self.dispatcher.register("crash", _raise_unexpected)
        cases = {
            "rpc error": {"jsonrpc": "2.0", "method": "fail"},
            "unexpected": {"jsonrpc": "2.0", "method": "crash"},
        }
        for label, message in cases.items():
            with self.subTest(case=label):
                self.assertIsNone(self.dispatcher.handle(message))

    def test_non_dict_message_is_invalid_request(self) -> None:
        cases = {
            "none": None,
            "string": "ping",
            "number": 1,
            "true": True,
        }
        for label, message in cases.items():
            with self.subTest(case=label):
                self.assertEqual(
                    self.dispatcher.handle(message),
                    error_response(None, INVALID_REQUEST, "invalid JSON-RPC request"),
                )

    def test_batch_list_input_is_invalid_request(self) -> None:
        cases = {
            "empty batch": [],
            "single request batch": [
                {"jsonrpc": "2.0", "id": 1, "method": "echo", "params": {}}
            ],
        }
        for label, message in cases.items():
            with self.subTest(case=label):
                self.assertEqual(
                    self.dispatcher.handle(message),
                    error_response(None, INVALID_REQUEST, "invalid JSON-RPC request"),
                )

    def test_missing_or_wrong_jsonrpc_version_is_invalid_request(self) -> None:
        cases = {
            "missing": {"id": 1, "method": "echo"},
            "1.0": {"jsonrpc": "1.0", "id": 1, "method": "echo"},
            "numeric": {"jsonrpc": 2.0, "id": 1, "method": "echo"},
            "null": {"jsonrpc": None, "id": 1, "method": "echo"},
        }
        for label, message in cases.items():
            with self.subTest(case=label):
                self.assertEqual(
                    self.dispatcher.handle(message),
                    error_response(None, INVALID_REQUEST, "invalid JSON-RPC request"),
                )

    def test_invalid_id_is_rejected(self) -> None:
        cases = {
            "true": True,
            "false": False,
            "infinity": math.inf,
            "nan": math.nan,
            "dict": {"n": 1},
            "list": [1],
        }
        for label, message_id in cases.items():
            with self.subTest(case=label):
                response = self.dispatcher.handle(
                    {"jsonrpc": "2.0", "id": message_id, "method": "echo"}
                )
                self.assertEqual(
                    response,
                    error_response(None, INVALID_REQUEST, "invalid JSON-RPC id"),
                )

    def test_missing_or_empty_method_is_invalid_request(self) -> None:
        cases = {
            "missing": {"jsonrpc": "2.0", "id": 1},
            "empty": {"jsonrpc": "2.0", "id": 1, "method": ""},
            "integer": {"jsonrpc": "2.0", "id": 1, "method": 1},
            "null": {"jsonrpc": "2.0", "id": 1, "method": None},
        }
        for label, message in cases.items():
            with self.subTest(case=label):
                self.assertEqual(
                    self.dispatcher.handle(message),
                    error_response(
                        1, INVALID_REQUEST, "method must be a non-empty string"
                    ),
                )


class ServeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.dispatcher = JsonRpcDispatcher()
        self.dispatcher.register("echo", _echo)

    def _serve(self, text: str) -> str:
        stdout = io.StringIO()
        serve(self.dispatcher, stdin=io.StringIO(text), stdout=stdout)
        return stdout.getvalue()

    def test_valid_line_writes_one_response(self) -> None:
        request = {"jsonrpc": "2.0", "id": 1, "method": "echo", "params": {"q": "ok"}}
        output = self._serve(json.dumps(request) + "\n")
        self.assertEqual(output.count("\n"), 1)
        self.assertEqual(json.loads(output), result_response(1, {"q": "ok"}))

    def test_blank_line_produces_no_output(self) -> None:
        cases = {
            "empty line": "\n",
            "spaces": "   \n",
            "tabs": "\t\n",
            "crlf blank": "\r\n",
        }
        for label, text in cases.items():
            with self.subTest(case=label):
                self.assertEqual(self._serve(text), "")

    def test_malformed_json_writes_parse_error(self) -> None:
        output = self._serve("{not json\n")
        self.assertEqual(
            json.loads(output),
            error_response(None, PARSE_ERROR, "parse error"),
        )

    def test_notification_producing_no_output(self) -> None:
        request = {"jsonrpc": "2.0", "method": "echo", "params": {"q": "ok"}}
        self.assertEqual(self._serve(json.dumps(request) + "\n"), "")

    def test_eof_returns_without_output(self) -> None:
        self.assertEqual(self._serve(""), "")

    def test_valid_request_after_blank_and_parse_error(self) -> None:
        request = {"jsonrpc": "2.0", "id": 2, "method": "echo", "params": {}}
        text = "\n{bad\n" + json.dumps(request) + "\n"
        lines = self._serve(text).splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])["error"]["code"], PARSE_ERROR)
        self.assertEqual(json.loads(lines[1]), result_response(2, {}))


class WriteMessageTests(unittest.TestCase):
    def test_writes_one_compact_json_line_and_flushes(self) -> None:
        stdout = FlushRecorder()
        payload = result_response(1, {"ok": True})
        write_message(stdout, payload)
        written = stdout.getvalue()
        self.assertEqual(written, json.dumps(payload, ensure_ascii=False, allow_nan=False) + "\n")
        self.assertEqual(written.count("\n"), 1)
        self.assertTrue(written.endswith("\n"))
        self.assertNotIn("\n", written[:-1])
        self.assertEqual(stdout.flush_count, 1)
        self.assertEqual(json.loads(written), payload)

    def test_non_ascii_is_written_unescaped(self) -> None:
        stdout = FlushRecorder()
        payload = result_response(1, {"text": "café 設計"})
        write_message(stdout, payload)
        written = stdout.getvalue()
        self.assertIn("café 設計", written)
        self.assertNotIn("\\u", written)
        self.assertEqual(json.loads(written), payload)
        self.assertEqual(stdout.flush_count, 1)

    def test_lone_surrogate_falls_back_to_json_escapes(self) -> None:
        stdout = FlushRecorder()
        payload = result_response("\udcff", None)
        write_message(stdout, payload)
        written = stdout.getvalue()
        self.assertIn("\\udcff", written)
        self.assertEqual(json.loads(written), payload)
        written.encode("utf-8")
        self.assertEqual(stdout.flush_count, 1)


if __name__ == "__main__":
    unittest.main()
