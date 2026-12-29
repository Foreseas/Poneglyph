---
name: test-the-built-in-roblox-studio-mcp-server
description: "use this when checking whether the MCP server built into Roblox Studio answers a local client, when a client cannot be set up through quick connect and must launch the server over stdio, or when a tool call such as execute_luau fails. Covers a minimal JSON-RPC handshake (initialize, notifications/initialized, tools/list) and listing open Studio instances with list_roblox_studios (Studio MCP testen, mcp.bat, stdio, JSON-RPC)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: studio/mcp (creator-docs c8bbcdb) and the MCP specification 2025-11-25 for transports, lifecycle, tools and pagination."
  not-checked: "code was not run in Roblox Studio; the probe was only run against a fake MCP server; the result format of list_roblox_studios and accepted protocol versions were not observed"
  resources: "references/background.md"
  tags: "roblox, studio, mcp, json-rpc, stdio, luau, testing"
  example-task: "Check from a terminal that the built-in Roblox Studio MCP server starts, lists its tools and sees the open Studio window."
---
# Test the built-in Roblox Studio MCP server

## When to use / not
- Use when you need to confirm that the MCP server built into Roblox Studio starts and answers, before relying on an AI client.
- Use when a tool call such as `execute_luau` fails and you need to see the raw JSON-RPC reply.
- Not for building Studio plugins.
- Not for driving Studio through an older external MCP server or plugin.
- Never connect an MCP client you do not trust; clients can read and modify any place you can open in Studio.

## Steps
1. **Check prerequisites:** latest Roblox Studio, a place open, and the server enabled: Assistant window, menu, Manage MCP Servers, Enable Studio as MCP server.
2. **Find the launcher:** on Windows the server is started with `cmd.exe /c` plus the `mcp.bat` file in the `Roblox` folder under `%LOCALAPPDATA%`; on macOS with the `StudioMCP` binary inside the Studio app. Confirm the file exists.
3. **Start it over stdio:** launch the command as a child process with pipes for stdin and stdout. Per the MCP stdio transport, messages are UTF-8 JSON-RPC, one per line.
4. **Handshake:** send `initialize` with the latest protocol version you support, your capabilities and client info, then wait with a timeout for the reply with the same ID. Use an older version such as 2024-11-05 only if your client supports it; the server may answer with another one. Disconnect if you do not support the returned version or the `tools` capability is missing. Only after accepting the reply, send `notifications/initialized`.
5. **List tools:** send `tools/list`, fail on JSON-RPC errors and follow `nextCursor` until no further page remains. Check each tool's advertised input schema.
6. **Find Studio:** first run `tools/call` for `list_roblox_studios` and inspect its result for `isError`. Entries include name, Studio instance ID and place ID; local places without a place ID are listed by name only. If there is no matching instance or the target is ambiguous, stop without reporting a connection.
7. **Call one Studio:** pass `studio_id` on `get_studio_state` and every other targeted call, even with one window open. The ID can change after a place closes. For `execute_luau`, also pass the code and a `datamodel_type` (`Edit`, `Client` or `Server`) and keep test code read-only.
8. **Close, also on failure:** close the child's stdin, wait for it to exit, and kill it if it does not.
9. **If nothing answers:** restart Studio and the client, check the launcher path, and check that the server is enabled.

A Python probe implementing these steps is in the background file.

## Pitfalls
- Calling `execute_luau` without `datamodel_type`, or with a datamodel that is not available in the current mode.
- Sleeping a fixed time instead of waiting for the reply with the matching ID.
- Omitting `studio_id` because only one Studio window is open.
- Treating a successful `initialize` as proof that a Studio session is attached; check `list_roblox_studios`.

Background, probe script and sources: [references/background.md](references/background.md).
