---
name: schedule-roblox-work-with-runservice-and-task
description: "use this when scheduling per-frame or delayed Luau code in Roblox with RunService and the task library — task.spawn, task.defer, task.delay, task.wait, task.cancel, replacing deprecated wait/spawn/delay, choosing between PreRender, PreAnimation, PreSimulation, PostSimulation, Heartbeat, and BindToRenderStep with RenderPriority, and migrating superseded RenderStepped and Stepped (Task Scheduler, Zeitplanung, Frame-Loop, RunService, Heartbeat, PreRender, task.wait, task.delay, Roblox, Luau)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "2026-12-29: scripting/scheduler, the task library and RobloxGlobals references, RunService and RenderPriority references (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; actual frame timing and render priority ordering not measured in Studio"
  resources: "references/background.md"
  tags: "roblox, runservice, task-library, scheduler, heartbeat, prerender, luau"
  example-task: "In Roblox, run a periodic server tick on RunService.Heartbeat, bind a lightweight client pre-render hook before the camera, and cancel a pending task.delay thread."
---
# Schedule Roblox work with RunService and task

## When to use / not
- Use when choosing between `task.spawn`, `task.defer`, `task.delay`, `task.wait`, and `task.cancel` for one-off or delayed execution.
- Use when picking the right `RunService` frame-lifecycle event (`PreRender`, `PreAnimation`, `PreSimulation`, `PostSimulation`, `Heartbeat`, or `BindToRenderStep`) and replacing legacy scheduling APIs.
- Not for running CPU-heavy loops across multiple cores; use Actors and Parallel Luau (see `parallelize-roblox-computation-with-actors`).
- Not for broader migration of deprecated BodyMovers, animation, or chat APIs (see `migrate-deprecated-roblox-apis`).
- Not for debugging deferred signal ordering on `Instance` events (see `understand-roblox-deferred-events`).
- Never use throttled legacy globals `wait()`, `spawn()`, or `delay()` in new code, and never run heavy logic in `PreRender` or `BindToRenderStep`.

## Steps
1. **Replace deprecated/legacy scheduling APIs:**
   - `wait()` / `wait(n)` -> `task.wait()` / `task.wait(n)`. `RunService.Heartbeat:Wait()` only waits for the next `Heartbeat` step, so use `task.wait(n)` for `n` seconds.
   - `spawn(f)`: The RobloxGlobals reference says `task.spawn` (immediate) supersedes it; the Task Scheduler guide prefers `task.defer`, which preserves deferred ordering until the end of the current resume point in the same frame, with `task.delay(0, f)` as an alternative. Choose `task.defer` when code after the call must still run first.
   - `delay(n, f)` -> `task.delay(n, f)` (resumes on next `Heartbeat` after `n` seconds).
   - `RunService.RenderStepped` (superseded) -> `RunService.PreRender` (client-only).
   - `RunService.Stepped` (superseded) -> `RunService.PreSimulation`.
2. **Choose the right `task` function:** pass extra arguments directly (`task.defer(fn, a, b)`) instead of wrapping in an anonymous closure. Use `task.wait(duration)` and read its returned actual elapsed time. Store the returned `thread` from `task.delay`/`task.defer` and call `task.cancel(thread)` if the work is no longer needed (cancellation raises an error if the thread is in a state that cannot be cancelled, such as the currently running thread; do not rely on particular states failing).
3. **Pick the right `RunService` frame step** (in per-frame order):
   - `PreRender(deltaTimeRender)`: client-only, before rendering; keep very light because rendering waits for it.
   - `PreAnimation(deltaTimeSim)`: after rendering, before animations run; adjust animation speed/priority.
   - `PreSimulation(deltaTimeSim)`: before physics simulation; adjust forces/velocities.
   - `PostSimulation(deltaTimeSim)`: right after physics simulation; make final post-physics adjustments.
   - `Heartbeat(deltaTime)`: end of frame after physics; default home for most game logic and waiting `task` threads, before replication send.
4. **Order client render callbacks with `BindToRenderStep`:** pass `(name, priority, fn)` where `priority` is an integer — always append `.Value` to `Enum.RenderPriority` (`First=0`, `Input=100`, `Camera=200`, `Character=300`, `Last=2000`). Guard client-only calls with `RunService:IsClient()` and remove with `RunService:UnbindFromRenderStep(name)`.
5. **Throttle periodic work and bound its lifetime:** accumulate `deltaTime` inside `Heartbeat` and disconnect the `RBXScriptConnection` when done. A `while ... do task.wait(n) end` loop is also fine if it has an exit condition tied to its owner; either style leaks only if nothing stops it (see `find-and-fix-roblox-memory-leaks`).

## Pitfalls
- Passing `Enum.RenderPriority.Camera` instead of `Enum.RenderPriority.Camera.Value` to `BindToRenderStep`.
- Calling `PreRender` or `BindToRenderStep` on the server (they are client-only).
- Relying on `task.cancel` always succeeding, for example on `coroutine.running()`; it can raise an error depending on the thread's state.
- Leaving `RunService` connections or `BindToRenderStep` bindings active after a feature or UI closes.

```luau
--!strict
local pending = task.delay(2, function(tag: string)
	print("Delayed:", tag)
end, "cleanup")
task.cancel(pending)
```

Background, full code example and sources: [references/background.md](references/background.md).
