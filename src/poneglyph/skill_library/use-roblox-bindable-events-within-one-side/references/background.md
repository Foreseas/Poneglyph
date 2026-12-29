# Use Roblox BindableEvents and BindableFunctions within one side — Background

## Same-side communication model
`BindableEvent` and `BindableFunction` communicate strictly within one side of the client-server boundary (server-to-server or client-to-client). They do not cross the network boundary.

- **`BindableEvent`** provides asynchronous, one-way messaging:
  - `BindableEvent:Fire(...: any): ()` — does not yield the caller.
  - `BindableEvent.Event: RBXScriptSignal<...any>` — each connected listener executes in its own thread, so an error in one listener does not stop other listeners. Execution order across multiple listeners is unpredictable; combine ordered steps into a single listener when order matters.
- **`BindableFunction`** provides synchronous, two-way callbacks:
  - `BindableFunction.OnInvoke: (...any) -> ...any` — only one callback can be assigned at a time; assigning again overwrites the previous callback. If the callback has no `return` statement, `Invoke()` returns `nil`.
  - `BindableFunction:Invoke(...: any): ...any` — yields the caller until `OnInvoke` returns. If `OnInvoke` was never set, the invoking script does not resume.

## Container placement and alternatives
- Place server-only bindables in `ServerScriptService`.
- Place client-only bindables in `ReplicatedStorage`.
- Prefer a `ModuleScript` when scripts on the same side need to share mutable state, object references, or metatables directly without copying (see `organize-roblox-scripts-and-modules`).

## Argument limitations
Both `BindableEvent:Fire()` and `BindableFunction:Invoke()` forward Roblox datatypes (`Enum`, `Instance`, etc.) and Luau primitives, with four documented restrictions:
1. **Non-string table keys:** keys that are an `Instance`, userdata, or function are automatically converted to strings.
2. **Mixed tables and `nil` values:** never pass a table mixing numeric and string keys (elements can be removed during transfer). Use either a pure numeric array or a pure string-keyed dictionary, and avoid `nil` values for any index.
3. **Table identities (copies):** tables passed in and returned out are copied; their table identity differs from the original. The guide does not promise a deep copy of arbitrary object graphs.
4. **Metatables:** all metatable information is stripped during transfer.

## Full standalone example (`--!strict`)
```luau
--!strict
local ServerScriptService = game:GetService("ServerScriptService")

-- Create server-side bindable instances (or retrieve pre-placed ones with WaitForChild).
local roundStarted = Instance.new("BindableEvent")
roundStarted.Name = "RoundStartedEvent"
roundStarted.Parent = ServerScriptService

local computeBonus = Instance.new("BindableFunction")
computeBonus.Name = "ComputeRoundBonus"

type RoundPayload = {
	RoundId: number,
	MapName: string,
}

-- Register BindableFunction.OnInvoke before any script calls Invoke().
computeBonus.OnInvoke = function(baseScore: number, streak: number): number
	return baseScore + math.max(0, streak) * 10
end
computeBonus.Parent = ServerScriptService

-- One-shot listener, connected before Fire.
roundStarted.Event:Once(function(payload: RoundPayload)
	print("Round started:", payload.RoundId, payload.MapName)
	-- Clean up only after the event has been handled.
	roundStarted:Destroy()
	computeBonus:Destroy()
end)

-- Pass a pure dictionary (no mixed numeric/string keys, no nil values, no metatables).
local roundInfo: RoundPayload = {
	RoundId = 1,
	MapName = "Harbor",
}
-- Invoke yields until OnInvoke returns; tables passed or returned are copied.
local totalScore: number = computeBonus:Invoke(100, 3)
print("Computed score:", totalScore)

roundStarted:Fire(roundInfo)

```

## Sources
- Roblox Creator Docs, Bindable events and callbacks: https://create.roblox.com/docs/scripting/events/bindable
- Roblox Engine API Reference, BindableEvent: https://create.roblox.com/docs/reference/engine/classes/BindableEvent
- Roblox Engine API Reference, BindableFunction: https://create.roblox.com/docs/reference/engine/classes/BindableFunction
- https://create.roblox.com/docs/scripting/events/deferred
