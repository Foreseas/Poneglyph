---
name: understand-roblox-deferred-events
description: "use this when writing or debugging Roblox event handlers under Workspace.SignalBehavior Deferred — Enum.SignalBehavior modes (Default, Immediate, Deferred, AncestryDeferred), engine resumption points, re-entrancy depth limit of 10, why Disconnect drops pending calls while Destroy still runs queued handlers, RBXScriptSignal:Once, and post-change Ancestry/Destroying timing (Deferred Events, verzögerte Events, SignalBehavior, Wiederaufnahmepunkt, Disconnect, Destroy, Once, Roblox, Luau)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: scripting/events/deferred and the SignalBehavior, RBXScriptSignal, Workspace and Instance references (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; deferred vs immediate event ordering not observed in a live Studio session"
  resources: "references/background.md"
  tags: "roblox, deferred-events, signalbehavior, events, rbxscriptsignal, scripting, luau"
  example-task: "Update Roblox event listeners to work reliably under Workspace.SignalBehavior.Deferred without race conditions on Destroy() or synchronous flag checks."
---
# Understand Roblox deferred events

## When to use / not
- Use when migrating a place to `Workspace.SignalBehavior = Enum.SignalBehavior.Deferred` or diagnosing event ordering bugs where callbacks run later than expected.
- Use when handling one-shot events, `Instance:Destroy()`, `Instance.Destroying`, or ancestry/property change listeners safely under deferred signaling.
- Not for choosing which frame-loop event or `task` function to schedule work on (see `schedule-roblox-work-with-runservice-and-task`).
- Not for general memory-leak hunting across disconnected connections and unparented instances (see `find-and-fix-roblox-memory-leaks`).
- Never assume an event handler has already run on the line immediately after triggering an event under `Deferred` mode.
- Never rely on `instance:Destroy()` alone to prevent already-queued event handlers from running; call `connection:Disconnect()` explicitly or guard the callback.

## Steps
1. **Know the `Enum.SignalBehavior` modes:** configured on `Workspace.SignalBehavior` in Studio (the Workspace reference tags it `NotScriptable`): `Default` (0, currently equivalent to `Immediate`, will switch to `Deferred`; template places use `Deferred`), `Immediate` (1), `Deferred` (2, recommended), and `AncestryDeferred` (3, deferred only for ancestry changes).
2. **Understand queuing and resumption points:** under `Deferred`, triggering an event queues its handlers at the back of the queue instead of interrupting the current script. Queued handlers resume at the next resumption point: input processing (`UserInputService`), `RunService.PreRender`, legacy `wait/spawn/delay` resumption, `RunService.PreAnimation`, `RunService.PreSimulation`, `RunService.PostSimulation`, `task.wait/spawn/delay` resumption, `RunService.Heartbeat`, and `DataModel:BindToClose`.
3. **Respect the re-entrancy limit:** events firing other events recursively hit a re-entrancy depth limit (currently 10) to prevent infinite event loops.
4. **Fix trigger-and-catch patterns:** do not read a flag set inside a listener right after a non-yielding trigger. Prefer returning the result directly. If you use `signal:Wait()`, the listener must be waiting before the event fires: for example, schedule the trigger with `task.defer` and wait immediately. A `Wait()` started after the trigger waits for a later event that may never come.
5. **Use `RBXScriptSignal:Once()` for one-shot events:** `signal:Once(fn)` cleanly handles first-occurrence listeners. If you use `Connect()`, calling `connection:Disconnect()` drops all pending queued invocations of that connection.
6. **Guard against `Destroy()` vs `Disconnect()`:** unlike `connection:Disconnect()`, calling `instance:Destroy()` disconnects the signal immediately **but still runs** any event handlers already queued for pending events. Disconnect explicitly and check validity inside callbacks with your own lifecycle flag. `instance.Parent == nil` alone is ambiguous, because a merely detached instance also has no parent.
7. **Capture state before ancestry/property changes:** under `Deferred`, `Destroying` and ancestry/property signals run **after** the change has completed (for example, children are already gone after `Destroy()`). Capture needed names or references before destroying.

## Pitfalls
- Reading a flag set by a listener right after calling a trigger function that does not yield; under `Deferred` it still holds the initial value.
- Expecting `part:GetChildren()` inside `part.Destroying` to still contain children after `part:Destroy()`.
- Assuming `instance:Destroy()` cancels already-queued callbacks the way `connection:Disconnect()` does.

```luau
--!strict
local readyEvent = Instance.new("BindableEvent")
readyEvent.Event:Once(function(status: string)
	print("Handled once under Deferred or Immediate:", status)
end)
readyEvent:Fire("ready")
```

Background, full code example and sources: [references/background.md](references/background.md).
