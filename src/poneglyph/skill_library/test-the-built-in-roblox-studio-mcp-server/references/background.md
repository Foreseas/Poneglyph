# Test the built-in Roblox Studio MCP server — Background

## Documented facts (create.roblox.com/docs/studio/mcp)
- The Studio MCP server is built into Roblox Studio. It runs as a local process and communicates with the AI client using stdio transport (standard input/output streams).
- Windows JSON configuration: `command: "cmd.exe"`, `args: ["/c", "<LOCALAPPDATA>/Roblox/mcp.bat"]`. CLI form: `cmd.exe /c` followed by the `mcp.bat` path under `%LOCALAPPDATA%`. macOS: `/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP`.
- Enable: Assistant, menu, Manage MCP Servers. A green indicator shows connected clients.
- `execute_luau`: runs Luau code in Studio, returns the result or an error. Requires specifying a `datamodel_type` (Edit, Client, or Server).
- `get_studio_state`: current state of Studio, including play state and available datamodel types.
- `list_roblox_studios`: lists connected Studio instances with name, Studio instance ID and place ID. Local places that have no place ID are listed by name only.
- Every tool call takes a `studio_id` naming the target instance. Calling `list_roblox_studios` is how the ID is found; check its advertised input schema in case it requires arguments.
- MCP clients can read and modify content in any place you can open in Studio; connect only clients you trust.
- Troubleshooting: restart Studio and the client, verify the command or binary path, check JSON syntax.

## MCP protocol
- stdio: UTF-8 JSON-RPC messages separated by newlines, with no embedded newlines.
- Lifecycle: the client proposes a version, and the server answers with that or another version it supports. The client sends `notifications/initialized` after initialization.
- Shutdown for stdio: close the child's input stream, wait for exit, then terminate or kill.

## Probe script (Python)
The documentation does not define the result fields of `list_roblox_studios`. Run the script once to print the listing, choose exactly one Studio ID, then rerun with that ID as the only argument. The script only checks that the text appears in the listing, so make sure you pass a Studio ID. Use a script file instead of inline quoting. Run one server process per probe.

```python
import json, os, queue, subprocess, sys, threading, time

SUPPORTED = ["2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05"]
TIMEOUT = 15

if os.name == "nt":
    cmd = ["cmd.exe", "/c", os.path.join(os.environ["LOCALAPPDATA"], "Roblox", "mcp.bat")]
else:
    cmd = ["/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP"]

p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, encoding="utf-8")
inbox, counter = queue.Queue(), [0]

def reader():
    for line in p.stdout:
        inbox.put(line)
    inbox.put(None)

def send(msg):
    p.stdin.write(json.dumps({"jsonrpc": "2.0", **msg}) + "\n")
    p.stdin.flush()

def request(method, params):
    counter[0] += 1
    rid = counter[0]
    send({"id": rid, "method": method, "params": params})
    deadline = time.monotonic() + TIMEOUT
    while True:
        try:
            line = inbox.get(timeout=max(0, deadline - time.monotonic()))
        except queue.Empty:
            raise RuntimeError(method + ": timeout")
        if line is None:
            raise RuntimeError(method + ": server closed stdout")
        msg = json.loads(line)
        if "method" in msg:  # notification or server request
            if "id" in msg:
                reply = {"result": {}} if msg["method"] == "ping" else {"error": {"code": -32601, "message": "unsupported"}}
                send({"id": msg["id"], **reply})
        elif msg.get("id") == rid:
            if "error" in msg:
                raise RuntimeError(f"{method}: {msg['error']}")
            return msg["result"]

def call(name, args):
    result = request("tools/call", {"name": name, "arguments": args})
    if result.get("isError"):
        raise RuntimeError(f"{name} failed: {result.get('content')}")
    return result

try:
    threading.Thread(target=reader, daemon=True).start()
    init = request("initialize", {"protocolVersion": SUPPORTED[0], "capabilities": {},
                                  "clientInfo": {"name": "probe", "version": "1.0"}})
    if init.get("protocolVersion") not in SUPPORTED:
        raise RuntimeError(f"unsupported protocol version {init.get('protocolVersion')}")
    if "tools" not in init.get("capabilities", {}):
        raise RuntimeError("server offers no tools")
    send({"method": "notifications/initialized"})

    tools, params = {}, {}
    for _ in range(50):
        page = request("tools/list", params)
        tools.update({t["name"]: t for t in page["tools"]})
        if not page.get("nextCursor"):
            break
        params = {"cursor": page["nextCursor"]}
    else:
        raise RuntimeError("too many tool pages")
    for needed in ("list_roblox_studios", "get_studio_state"):
        if needed not in tools:
            raise RuntimeError(needed + " is not offered")
    schema = tools["list_roblox_studios"].get("inputSchema", {})
    if schema.get("required"):
        raise RuntimeError(f"list_roblox_studios needs arguments: {schema['required']}")

    listing = call("list_roblox_studios", {})
    text = json.dumps(listing, ensure_ascii=False)
    print(text)
    if len(sys.argv) != 2 or sys.argv[1] not in text:
        sys.exit("No target confirmed. Pick one Studio ID from the listing and rerun with it as argument.")
    print(json.dumps(call("get_studio_state", {"studio_id": sys.argv[1]}), ensure_ascii=False))
    print("Handshake and targeted call succeeded.")
finally:
    try:
        p.stdin.close()
    except OSError:
        pass
    try:
        p.wait(timeout=5)
    except subprocess.TimeoutExpired:
        if os.name == "nt":  # cmd.exe /c starts a child process
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
        p.kill()
        p.wait()
```

## Sources
- https://create.roblox.com/docs/studio/mcp
- https://modelcontextprotocol.io/specification/2025-11-25/basic/transports
- https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle
- https://modelcontextprotocol.io/specification/2025-11-25/server/tools
- https://modelcontextprotocol.io/specification/2025-11-25/server/utilities/pagination
