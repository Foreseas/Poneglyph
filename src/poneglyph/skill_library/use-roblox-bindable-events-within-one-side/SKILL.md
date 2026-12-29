---
name: use-roblox-bindable-events-within-one-side
description: "use this when scripts on the same side of the Roblox client-server boundary need to communicate with BindableEvent or BindableFunction — Fire and Event, Invoke and OnInvoke, ServerScriptService vs ReplicatedStorage placement, table copying, stripped metatables, mixed-table and non-string key pitfalls, and when to prefer ModuleScript instead (BindableEvent, BindableFunction, serverintern, clientintern, Skript-Kommunikation, Ereignisse, Rückruf, Roblox, Luau)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: scripting/events/bindable, scripting/events/deferred and the BindableEvent and BindableFunction references (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; runtime argument copying and callback behavior not tested in a live place"
  resources: "references/background.md"
  tags: "roblox, bindableevent, bindablefunction, events, callbacks, scripting, luau"
  example-task: "Notify multiple Roblox server scripts when a round starts via BindableEvent and compute a bonus score synchronously via BindableFunction."
---
# Use Roblox BindableEvents and BindableFunctions within one side

## When to use / not
- Use when decoupled scripts on the **same side** (server-to-server or client-to-client) need one-way custom events (`BindableEvent`) or synchronous two-way callbacks (`BindableFunction`).
- Use when checking Bindable argument serialization limits (copied tables, stripped metatables, mixed-table and key coercion rules).
- Not for communication across the client-server boundary; use remotes instead (see `choose-roblox-remotes-events-functions-unreliable`).
- Not for sharing mutable table references, OOP objects with metatables, or direct state between scripts on the same side; prefer a `ModuleScript` (see `organize-roblox-scripts-and-modules`).
- Not for cross-thread communication between `Actor` instances in Parallel Luau; use `Actor:SendMessage` or `SharedTable` (see `parallelize-roblox-computation-with-actors`).
- Never call `BindableFunction:Invoke()` without ensuring `OnInvoke` will be assigned; the caller waits for a callback, indefinitely if none is ever set.

## Steps
1. **Pick the right primitive:** use `BindableEvent` for asynchronous, one-way broadcasts (`Fire` does not yield; each connected listener runs in its own thread so one error does not stop others). Use `BindableFunction` for synchronous request-response (`Invoke` yields until `OnInvoke` returns).
2. **Place instances by side:** place server-to-server bindables in `ServerScriptService` and client-to-client bindables in `ReplicatedStorage`.
3. **Wire `BindableEvent`:** connect listeners to `bindableEvent.Event:Connect(fn)` and trigger with `bindableEvent:Fire(...)`. Store the returned `RBXScriptConnection` so you can call `Disconnect()` on cleanup, but only after pending events have been handled, since `Disconnect()` drops queued invocations under deferred events. For exactly one invocation, connect with `Once()` before `Fire` (see `find-and-fix-roblox-memory-leaks`).
4. **Do not rely on listener order:** multiple functions connected to one `BindableEvent` run in an unpredictable order. If order matters, combine them into one connected function.
5. **Wire `BindableFunction`:** assign exactly one callback to `bindableFunction.OnInvoke = fn` before parenting it where other scripts can find it. Reassigning `OnInvoke` overwrites the previous callback; omitting `return` yields `nil`.
6. **Pass clean tables only:** pass either a pure array (numeric indices) or a pure dictionary (string keys), with no `nil` values for any index. Never pass mixed numeric/string tables (elements can be dropped) or non-string keys such as `Instance`, userdata, or functions (Roblox coerces those keys to strings).
7. **Account for copies and lost metatables:** tables passed to or returned from bindables are copied (their identity differs) and lose their metatables. The docs do not describe a general deep copy of arbitrary object graphs. Pass plain data records or IDs, not class instances with metatables.

## Pitfalls
- Calling `Invoke()` when `OnInvoke` is not set: the caller waits until a callback exists, and forever if none is ever assigned.
- Mutating a table received in `Event` or `OnInvoke` and expecting the sender's table to change.
- Passing an OOP table and wondering why metatable methods or `__index` fields vanished.
- Passing a mixed table or an `Instance`-keyed table through `Fire()` or `Invoke()`.

```luau
--!strict
local roundStarted = Instance.new("BindableEvent")
roundStarted.Event:Once(function(roundId: number)
	print("Round started:", roundId)
end)
roundStarted:Fire(1)
```

Background, full code example and sources: [references/background.md](references/background.md).
