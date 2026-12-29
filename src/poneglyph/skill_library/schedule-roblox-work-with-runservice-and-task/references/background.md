# Schedule Roblox work with RunService and task — Background

## `task` library vs. legacy globals
The `task` library schedules threads directly through the Roblox engine task scheduler without the legacy throttling of `wait()`, `spawn()`, and `delay()`:

| Legacy / Superseded API | Modern Replacement | Notes |
| --- | --- | --- |
| `wait()` / `wait(n)` | `task.wait()` / `task.wait(n)` | Yields until duration elapses, resumes on next `Heartbeat`, returns actual elapsed seconds. `task.wait()` defaults to `0`. `RunService.Heartbeat:Wait()` waits only until the next step, so it is an alternative only for `wait()` without a duration. |
| `spawn(f)` | `task.spawn(f, ...)` or `task.defer(f, ...)` | The RobloxGlobals reference says `task.spawn` (immediate) supersedes it; the Task Scheduler guide prefers `task.defer`, which preserves deferred ordering until the end of the current resume point in the same frame, with `task.delay(0, f)` as an alternative. Choose `task.defer` when code after the call must still run first. |
| `delay(n, f)` | `task.delay(n, f, ...)` | Schedules thread to resume after `n` seconds on the next `Heartbeat` step. |
| `RunService.RenderStepped` | `RunService.PreRender` | Superseded; client-only, runs prior to rendering. |
| `RunService.Stepped` | `RunService.PreSimulation` | Superseded; runs prior to physics simulation. |

Use `task.cancel(thread)` to cancel and close a scheduled thread before it resumes. Cancellation fails with an error when a thread's state makes it impossible, for example the currently executing thread or one that resumed another coroutine. The reference says code should not rely on specific states failing.

Whether periodic work leaks depends on its lifetime and cancellation, not on whether it uses a waiting loop or a `Heartbeat` connection.

## `RunService` per-frame lifecycle
1. **`PreRender(deltaTimeRender: number)`** — client-only (`LocalScript`, `ModuleScript` required by client, or `Script` with `RunContext.Client`). Runs before rendering; keep minimal so rendering is not blocked.
   - **`RunService:BindToRenderStep(name: string, priority: number, func: (delta: number) -> ())`** runs ordered client render callbacks. Lower priority runs earlier; equal priorities run in random order. Use `Enum.RenderPriority.*.Value` (`First=0`, `Input=100`, `Camera=200`, `Character=300`, `Last=2000`). Remove with `RunService:UnbindFromRenderStep(name)` (no-op if not bound).
2. **`PreAnimation(deltaTimeSim: number)`** — after rendering, before animations step. Useful for adjusting animation speed or priority.
3. **`PreSimulation(deltaTimeSim: number)`** — before physics simulation (which may sub-step multiple times). Useful for setting velocities or forces.
4. **`PostSimulation(deltaTimeSim: number)`** — right after physics simulation completes, before `Heartbeat`.
5. **`Heartbeat(deltaTime: number)`** — end of frame after physics; where most game logic and waiting `task` threads run, followed by replication send.

## Full standalone example (`--!strict`)
```luau
--!strict
local RunService = game:GetService("RunService")

-- 1. Periodic server/client work on RunService.Heartbeat with an accumulator.
local TICK_INTERVAL = 0.5
local elapsed = 0
local tickCount = 0

local heartbeatConn: RBXScriptConnection? = nil
heartbeatConn = RunService.Heartbeat:Connect(function(deltaTime: number)
	elapsed += deltaTime
	if elapsed < TICK_INTERVAL then
		return
	end
	elapsed -= TICK_INTERVAL
	tickCount += 1
	print("Tick", tickCount)

	if tickCount >= 4 and heartbeatConn then
		heartbeatConn:Disconnect()
		heartbeatConn = nil
	end
end)

-- 2. Client-only pre-render binding using Enum.RenderPriority.*.Value.
local RENDER_BINDING = "HudBeforeCamera"
if RunService:IsClient() then
	RunService:BindToRenderStep(RENDER_BINDING, Enum.RenderPriority.Camera.Value - 1, function(deltaTime: number)
		-- Keep PreRender / BindToRenderStep work lightweight so rendering is not stalled.
		if deltaTime > 0 then
			RunService:UnbindFromRenderStep(RENDER_BINDING)
		end
	end)
end

-- 3. Prefer task.spawn, task.defer, task.delay, task.wait, and task.cancel over legacy globals.
local function logItem(label: string, value: number)
	print(label, value)
end

task.spawn(logItem, "immediate", 1)
task.defer(logItem, "deferred", 2)

local pendingThread = task.delay(5, function()
	print("This delayed work is cancelled before running.")
end)

-- Cancel a scheduled thread before it resumes (never cancel coroutine.running()).
task.cancel(pendingThread)

local waitedSeconds = task.wait(0.1)
print("Waited seconds:", waitedSeconds)
```

## Sources
- Roblox Creator Docs, Schedule code: https://create.roblox.com/docs/scripting/scheduler
- Roblox Engine API Reference, task library: https://create.roblox.com/docs/reference/engine/libraries/task
- Roblox Engine API Reference, RunService: https://create.roblox.com/docs/reference/engine/classes/RunService
- Roblox Engine API Reference, RenderPriority: https://create.roblox.com/docs/reference/engine/enums/RenderPriority
- Roblox Engine API Reference, RobloxGlobals: https://create.roblox.com/docs/reference/engine/globals/RobloxGlobals
