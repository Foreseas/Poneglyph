# Migrate deprecated Roblox APIs: background

## Mapping from legacy APIs to their successors
| Deprecated API | Replacement | Notes |
|---|---|---|
| `wait(n)` | `task.wait(n)` | Unthrottled yield on current thread |
| `spawn(fn)` | `task.spawn(fn)` (named successor) | Legacy: at least 29 ms delay. `task.spawn`: immediately. `task.defer`: end of the current resumption point, same frame. For a later frame, wait on `Heartbeat` first. |
| `delay(n, fn)` | `task.delay(n, fn)` | Cancellable via `task.cancel(thread)` |
| `elapsedTime()` | `os.clock()` | High-precision elapsed seconds (arbitrary baseline) |
| `Humanoid:LoadAnimation` | `Animator:LoadAnimation` | Same for `AnimationController:LoadAnimation` |
| `Humanoid:GetPlayingAnimationTracks` | `Animator:GetPlayingAnimationTracks` | Deprecated on Humanoid |
| `BodyVelocity` | `LinearVelocity` | Requires `Attachment0` |
| `BodyGyro` | `AlignOrientation` | Legacy orientation mover |
| `BodyPosition` | `AlignPosition` | Legacy position mover |
| `BodyForce` / `BodyThrust` | `VectorForce` | Constant/relative force |
| `BodyAngularVelocity` | `AngularVelocity` | Rotational velocity |
| `RocketPropulsion` | `LineForce` + `AlignOrientation` | Class reference names `LineForce`; conversion notes combine it with `AlignOrientation` for facing |
| `Chat` (service) | `TextChatService` | Deprecated service |

## Example: modern replacements in Luau
```luau
--!strict
local function scheduleOneShot(delaySeconds: number, fn: () -> ()): thread
	return task.delay(delaySeconds, fn)
end

local RunService = game:GetService("RunService")

local function loadRigTrack(humanoid: Humanoid, animation: Animation): AnimationTrack
	assert(humanoid:IsDescendantOf(workspace), "Humanoid must be in Workspace before LoadAnimation")
	local existing = humanoid:FindFirstChildOfClass("Animator")
	local animator = if existing then existing else (if RunService:IsServer() then Instance.new("Animator") else nil)
	assert(animator ~= nil, "Animator must be created on the server first")
	if animator.Parent == nil then
		animator.Parent = humanoid
	end
	return animator:LoadAnimation(animation)
end

-- Constructor: call once per part, keep the result and only change VectorVelocity later.
local function createLinearVelocity(part: BasePart, velocity: Vector3): LinearVelocity
	local attachment = Instance.new("Attachment")
	attachment.Parent = part
	local lv = Instance.new("LinearVelocity")
	lv.Attachment0 = attachment
	lv.VectorVelocity = velocity
	lv.MaxForce = 10000
	lv.Parent = part
	return lv
end

return { scheduleOneShot = scheduleOneShot, loadRigTrack = loadRigTrack, createLinearVelocity = createLinearVelocity }
```

## Result format
Migration table per file/module (old API -> new API -> verification note) plus remaining legacy exceptions.

## Failure cases
- Force magnitude feels different after replacing BodyMovers: verify mass units, `RelativeTo`, and `MaxForce` / `Responsiveness`.
- `os.clock()` differs across machines: never compare `os.clock()` between client and server; use `Workspace:GetServerTimeNow()` for cross-boundary timestamps.

## Sources
- [Roblox Engine API: task library](https://create.roblox.com/docs/reference/engine/libraries/task)
- [Roblox Engine API: RobloxGlobals](https://create.roblox.com/docs/reference/engine/globals/RobloxGlobals)
- [Roblox: Mover Constraints (legacy conversion notes)](https://create.roblox.com/docs/physics/mover-constraints)
- [Roblox Engine API: Humanoid](https://create.roblox.com/docs/reference/engine/classes/Humanoid)
- [Roblox Engine API: Animator](https://create.roblox.com/docs/reference/engine/classes/Animator)
- [Roblox Engine API: TextChatService](https://create.roblox.com/docs/reference/engine/classes/TextChatService)
- [Roblox Engine API: Chat (deprecated)](https://create.roblox.com/docs/reference/engine/classes/Chat)
