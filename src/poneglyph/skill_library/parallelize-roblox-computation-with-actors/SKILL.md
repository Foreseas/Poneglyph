---
name: parallelize-roblox-computation-with-actors
description: "use this when parallelizing CPU-heavy Luau work across cores in Roblox using Parallel Luau and Actors — Actor isolation and separate Luau VMs, task.desynchronize and task.synchronize, ConnectParallel, Actor:SendMessage, BindToMessage, BindToMessageParallel, SharedTable and SharedTableRegistry, thread safety levels, and worker pool sizing (Parallel Luau, Multithreading, Actor, SharedTable, mehrere Kerne, desynchronize, synchronize, Roblox, Luau)."
metadata:
  version: "1.0.2"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-26 (markdown versions, HTTP 200): scripting/multithreading, reference/engine/classes/Actor, reference/engine/datatypes/SharedTable, reference/engine/classes/SharedTableRegistry, reference/engine/libraries/task, and reference/engine/datatypes/RBXScriptSignal. 2026-12-29: Actor inheritance in the Actor reference versus scripting/multithreading, message binding and Instance:Clone (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; multi-core speedup and thread-safety runtime checks not tested in Studio"
  resources: "references/background.md"
  tags: "roblox, parallel-luau, actor, multithreading, sharedtable, performance, luau"
  example-task: "Distribute procedural noise chunk calculations in Roblox across a pool of worker Actors with BindToMessageParallel and gather the results by chunk ID."
---
# Parallelize Roblox computation with Actors

## When to use / not
- Use when CPU-heavy, independent tasks (such as procedural terrain/noise generation, batch raycast validation, or NPC simulation) bottleneck a single serial thread.
- Use when designing cross-Actor communication with `Actor:SendMessage`, `BindToMessageParallel`, `SharedTable`, and `SharedTableRegistry`.
- Not for simple single-threaded delays or frame loops without CPU contention (see `schedule-roblox-work-with-runservice-and-task`).
- Not for diagnosing general GPU, memory, or network bottlenecks before profiling (see `profile-and-speed-up-a-roblox-game`).
- Never call `require()` inside a desynchronized parallel phase; require modules in serial first.
- Never write to unsafe DataModel properties or instances while desynchronized; call `task.synchronize()` first.

## Steps
1. **Split work across multiple `Actor` instances:** an `Actor` (the engine reference lists `Model` as its base class, while the Parallel Luau guide says `DataModel`; trust the reference) is the unit of parallel execution. Scripts inside the same `Actor` still run serially with respect to each other, so create multiple `Actor`s by logical unit (avoid nesting `Actor`s; a nested script belongs to its closest ancestor `Actor`).
2. **Account for per-Actor Luau VMs:** each `Actor` runs in its own Luau VM. `ModuleScript`s required by an `Actor` are **not** shared or cached across `Actor`s or with the main thread — module-level state is isolated per `Actor`. Also, `script:GetActor()` returns `nil` inside a `ModuleScript` unless that `ModuleScript` is a descendant of the `Actor`.
3. **Enter and exit parallel execution cleanly:**
   - Call `task.desynchronize()` to yield and resume in the parallel phase, or connect directly in parallel with `signal:ConnectParallel(fn)` / `actor:BindToMessageParallel(topic, fn)`.
   - Call `task.synchronize()` before mutating DataModel instances, terrain, or any API whose thread safety is **Unsafe** (the default when unspecified).
4. **Communicate via Actor messaging:** call `actor:SendMessage(topic, ...)` (asynchronous, non-blocking) from serial or parallel code, and receive only in scripts descending from that `Actor` via `actor:BindToMessage(topic, fn)` (serial) or `actor:BindToMessageParallel(topic, fn)` (parallel). Arguments are passed by copy across VMs and functions cannot be passed. Dispatch work only after each worker has bound its handler and reported ready, and collect results by job ID.
5. **Share large state via `SharedTable`:** create with `SharedTable.new(t?)` and share through `SharedTableRegistry:SetSharedTable(name, st)` / `GetSharedTable(name)` or by passing it in `SendMessage` (no data copy). Use atomic `SharedTable.increment`, `SharedTable.update`, and `SharedTable.cloneAndFreeze`. Keys must be strings or nonnegative integers `< 2^32`; values must be boolean, number, vector, string, `SharedTable`, or serializable datatypes.
6. **Size work units and Actor count sensibly:** avoid long, unyielding computations even in parallel (they still stall the frame). Using more `Actor`s than CPU cores (e.g., 64 vs. 4 for independent raycast workers) improves load balancing, while keeping logical units maintainable.

## Pitfalls
- Putting all scripts under one `Actor` and expecting parallel speedup (scripts in one `Actor` still run serially).
- Assuming a `ModuleScript` cache is shared across `Actor`s (each `Actor` has its own VM).
- Sending large Luau tables repeatedly through `Actor:SendMessage` instead of a `SharedTable` (every message copies Luau tables across VM boundaries).
- Calling `require()` or writing DataModel properties before `task.synchronize()`.
- Cloning the coordinator script while parenting each clone's `Actor` under it: `Clone()` copies descendants too, so nested copies multiply. Clone a separate template and keep the pool elsewhere.

```luau
--!strict
local RunService = game:GetService("RunService")
-- Must run in a Script descending from an Actor.
local conn = RunService.Heartbeat:ConnectParallel(function(dt: number)
	local sample = math.noise(dt, 0.5, 1.0)
	task.synchronize()
	print(sample)
end)
local function stop()
	conn:Disconnect() -- call during cleanup
end
task.delay(5, stop)
```

Background, full code example and sources: [references/background.md](references/background.md).
