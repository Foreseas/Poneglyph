# Understand Roblox deferred events — Background

## Immediate vs. Deferred execution
`Workspace.SignalBehavior` (configured in Studio on `Workspace`) controls when Luau event handlers run:

| `Enum.SignalBehavior` | Value | Behavior |
| --- | --- | --- |
| `Default` | 0 | Currently equivalent to `Immediate`, planned to switch to `Deferred`; template places default to `Deferred`. |
| `Immediate` | 1 | Event handlers resume immediately when the event occurs. |
| `Deferred` | 2 | Recommended; handlers are queued and resumed at the next engine resumption point. |
| `AncestryDeferred` | 3 | Equivalent to `Deferred`, but only for ancestry-change events. |

Total execution time is similar, but ordering changes: under `Deferred`, an event triggered inside another handler is appended to the back of the queue instead of interrupting mid-execution. Re-entrancy protection stops chained events after a depth limit (currently 10).

## Engine resumption points
Deferred event handlers resume at the next resumption point:
- Input processing (once per input via `UserInputService`)
- `RunService.PreRender`
- Legacy waiting script resumption (`wait()`, `spawn()`, `delay()`)
- `RunService.PreAnimation`
- `RunService.PreSimulation`
- `RunService.PostSimulation`
- `task` waiting script resumption (`task.wait()`, `task.spawn()`, `task.delay()`)
- `RunService.Heartbeat`
- `DataModel:BindToClose`

## Three affected patterns and fixes
1. **Trigger and catch mid-execution:** reading a flag set inside a listener on the very next line after a non-yielding trigger fails under `Deferred` because the listener has not run yet. Return values directly, or arrange for `RBXScriptSignal:Wait()` to be waiting before the trigger fires (see Pattern 2 below).
2. **Disconnect vs. Destroy:** `RBXScriptConnection:Disconnect()` drops all pending queued invocations for that connection. Other disconnection paths such as `Instance:Destroy()` disconnect immediately **but still run** already-queued handlers. Prefer `RBXScriptSignal:Once()` for first-occurrence listeners, and explicitly `Disconnect()` plus guard against destroyed state when tearing down. Track teardown with your own flag; `Parent == nil` is also true for an instance that was only detached.
3. **Ancestry and `Destroying` timing:** under `Deferred`, handlers fire after the ancestry/property mutation has already taken effect (after `part:Destroy()`, the instance is already destroyed and its children are gone). Capture any metadata you need before calling `Destroy()`.

## Full standalone example (`--!strict`)
```luau
--!strict
local Workspace = game:GetService("Workspace")

-- Pattern 1: Use Once() for first-occurrence listeners instead of Connect + Disconnect races.
local readyEvent = Instance.new("BindableEvent")
readyEvent.Event:Once(function(status: string)
	print("Ready once:", status)
end)
readyEvent:Fire("ok")
readyEvent:Fire("ignored")

-- Pattern 2: Schedule the trigger, then start waiting at once so the event cannot be missed.
local function waitForPing(event: BindableEvent): string
	task.defer(function()
		event:Fire("pong")
	end)
	local reply: string = event.Event:Wait()
	return reply
end

local pingEvent = Instance.new("BindableEvent")
print("Deferred reply:", waitForPing(pingEvent))

-- Pattern 3: Disconnect explicitly and capture state before Destroy().
-- Under Deferred SignalBehavior, Destroy() still lets already-queued handlers run,
-- and Destroying runs after the instance has been destroyed.
local part = Instance.new("Part")
part.Name = "TempMarker"
part.Parent = Workspace

local capturedName = part.Name
local isDestroyed = false

local changedConn = part.AttributeChanged:Connect(function(attrName: string)
	if isDestroyed then
		return
	end
	print("Attribute changed on", capturedName, attrName)
end)

part.Destroying:Once(function()
	isDestroyed = true
	print("Destroying handler for:", capturedName)
end)

part:SetAttribute("State", "Active")
isDestroyed = true
changedConn:Disconnect()
part:Destroy()

readyEvent:Destroy()
pingEvent:Destroy()
```

## Sources
- Roblox Creator Docs, Deferred engine events: https://create.roblox.com/docs/scripting/events/deferred
- Roblox Engine API Reference, SignalBehavior: https://create.roblox.com/docs/reference/engine/enums/SignalBehavior
- Roblox Engine API Reference, RBXScriptSignal: https://create.roblox.com/docs/reference/engine/datatypes/RBXScriptSignal
- https://create.roblox.com/docs/reference/engine/classes/Workspace
- https://create.roblox.com/docs/reference/engine/classes/Instance
