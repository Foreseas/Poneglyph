# Parallelize Roblox computation with Actors — Background

## Actors, VMs, and execution phases
An `Actor` (the `Actor` API reference lists `Model` as base class; the Parallel Luau guide says `DataModel`, which contradicts it) isolates scripts into their own Luau VM so the engine can run multiple `Actor`s concurrently across CPU cores:
- Scripts under the same `Actor` always execute sequentially relative to one another; parallel speedup requires multiple `Actor`s.
- Each `Actor` runs its own Luau VM, so `ModuleScript` state is isolated per `Actor` and not shared with other `Actor`s or the main thread.
- `script:GetActor()` returns the owning `Actor?`, or `nil` if outside an `Actor` (or inside a `ModuleScript` that is not a descendant of the `Actor`).
- Code under an `Actor` starts in serial until it yields via `task.desynchronize()` or enters a parallel callback via `RBXScriptSignal:ConnectParallel()` or `Actor:BindToMessageParallel()`. Call `task.synchronize()` to return to serial execution. `require()` cannot be called while desynchronized.

## Thread safety levels
When an API member does not list a thread safety tag, its default is **Unsafe**:

| Level | Properties | Functions |
| --- | --- | --- |
| **Unsafe** (default) | Cannot read or write in parallel | Cannot call in parallel |
| **Read Parallel** | Can read, cannot write in parallel | N/A |
| **Local Safe** | Read/write within same Actor; read-only from other Actors | Callable within same Actor only |
| **Safe** | Can read and write | Callable in parallel |

## Cross-thread communication
1. **Actor messaging:** `Actor:SendMessage(topic, ...)` is asynchronous and non-blocking. Descendant scripts bind with `Actor:BindToMessage(topic, fn)` (serial) or `Actor:BindToMessageParallel(topic, fn)` (parallel), returning an `RBXScriptConnection`. Multiple callbacks can bind to the same topic. Arguments are passed by copy across VMs, and functions cannot be passed.
2. **`SharedTable` and `SharedTableRegistry`:** `SharedTable` provides atomic, copy-free shared state across `Actor`s (accessible by name via `SharedTableRegistry:GetSharedTable(name)` / `SetSharedTable(name, st?)`, or passed via `SendMessage` without copying). Supported keys: string or nonnegative integer `< 2^32`. Supported values: boolean, number, vector, string, `SharedTable`, or serializable datatypes. Key methods: `SharedTable.new`, `clear`, `clone`, `cloneAndFreeze`, `increment`, `isFrozen`, `size`, `update`.
3. **Direct DataModel access:** possible for reads of Read Parallel/Safe properties, but writing requires `task.synchronize()`, which reduces parallel gains if done frequently.

## Worker pool example (`--!strict`)
`ReplicatedStorage.ChunkWorker` (a `Script` without children; one per server coordinator):
```luau
--!strict
local actor = script:GetActor()
assert(actor, "ChunkWorker must run inside an Actor")
local results = actor:WaitForChild("ResultEvent") :: BindableEvent

local connection = actor:BindToMessageParallel("ComputeChunk", function(jobId: number, scale: number)
	local sample = math.noise(jobId * scale, 0.5, 1.0)
	task.synchronize()
	results:Fire(jobId, sample)
end)
actor.Destroying:Once(function()
	connection:Disconnect()
end)
actor:SetAttribute("Ready", true) -- only after the handler is bound
```

Coordinator `Script` in `ServerScriptService`:
```luau
--!strict
local template = game:GetService("ReplicatedStorage"):WaitForChild("ChunkWorker") :: Script
local WORKERS, JOBS = 4, 16

local pool = Instance.new("Folder") -- outside the template
pool.Name = "ChunkPool"
pool.Parent = script

local results: { [number]: number } = {}
local done = 0
local workers: { Actor } = {}
for i = 1, WORKERS do
	local worker = Instance.new("Actor")
	worker.Name = "Worker" .. i
	local ev = Instance.new("BindableEvent")
	ev.Name = "ResultEvent"
	ev.Parent = worker
	ev.Event:Connect(function(jobId: number, sample: number)
		if results[jobId] == nil then
			results[jobId] = sample
			done += 1
		end
	end)
	template:Clone().Parent = worker
	worker.Parent = pool
	workers[i] = worker
end
assert(#pool:GetDescendants() == WORKERS * 3, "unexpected extra descendants")

local deadline = os.clock() + 10
local function waitFor(ready: () -> boolean): boolean
	while not ready() do
		if os.clock() > deadline then
			return false
		end
		task.wait()
	end
	return true
end

local allReady = waitFor(function()
	for _, w in workers do
		if w:GetAttribute("Ready") ~= true then
			return false
		end
	end
	return true
end)
if allReady then
	for jobId = 1, JOBS do
		workers[(jobId - 1) % WORKERS + 1]:SendMessage("ComputeChunk", jobId, 0.25)
	end
	if not waitFor(function() return done == JOBS end) then
		warn("timed out with", done, "of", JOBS, "results")
	end
else
	warn("workers did not become ready")
end
pool:Destroy()
```

Each `Actor` holds two children, so the assertion expects exactly four `Actor`s and four worker scripts. The computation here is tiny on purpose; real work units must be large enough to pay for the overhead.

## Sources
- Roblox Creator Docs, Parallel Luau: https://create.roblox.com/docs/scripting/multithreading
- Roblox Engine API Reference, Actor: https://create.roblox.com/docs/reference/engine/classes/Actor
- Roblox Engine API Reference, SharedTable: https://create.roblox.com/docs/reference/engine/datatypes/SharedTable
- Roblox Engine API Reference, SharedTableRegistry: https://create.roblox.com/docs/reference/engine/classes/SharedTableRegistry
- Roblox Engine API Reference, task library: https://create.roblox.com/docs/reference/engine/libraries/task
- Roblox Engine API Reference, RBXScriptSignal: https://create.roblox.com/docs/reference/engine/datatypes/RBXScriptSignal
