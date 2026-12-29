# Review AI-generated Luau code: background

## Notes
AI-generated code can mix legacy Roblox idioms with plausible-sounding but nonexistent API names or client-trusting shortcuts. Always cross-check unfamiliar classes, methods, and enums against the official Roblox Engine API Reference before shipping.

## Review checklist (quick pass)
- **Security:** server validates `typeof`, finite numbers (`x == x` and `math.abs(x) < math.huge`), length limits on strings/tables, rate limits, ownership, and line-of-sight/range.
- **No unsafe dynamic code:** flag unexpected `require(<number>)`, `loadstring`, obfuscated strings, or unrequested `HttpService` calls.
- **Deprecated APIs:** `wait`/`spawn`/`delay`/`elapsedTime` -> `task.*` / `os.clock`; `Body*` -> mover constraints; `Humanoid:LoadAnimation` -> `Animator:LoadAnimation`; `Chat` -> `TextChatService`.
- **Memory & cleanup:** disconnect `RBXScriptConnection`s, cancel `task.delay`/`task.spawn` threads with `task.cancel`, clear player-keyed tables on `Players.PlayerRemoving`.
- **Persistence:** `pcall` on every DataStore/HTTP/Marketplace call and `UpdateAsync` over `SetAsync` for currencies/inventories. Retry only transient failures of operations that are safe to repeat, with backoff, a cap on attempts, and in order per key so an older retry cannot overwrite newer data. A failed call may still have written, so check with `GetAsync` and `DataStoreGetOptions.UseCache = false`.

## Example: partial check for a RemoteEvent handler
This covers input shape, a server-side catalog and a cooldown only. A real handler also checks responsibility and current rights.
```luau
--!strict
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local requestAction = ReplicatedStorage:WaitForChild("RequestAction") :: RemoteEvent
local lastUse: { [number]: number } = {}
local COOLDOWN_SECONDS = 1.0
-- Server-owned catalog of allowed actions.
local ACTIONS: { [string]: boolean } = { wave = true, cheer = true }

local function onRequest(player: Player, actionId: unknown): ()
	if typeof(actionId) ~= "string" or #actionId == 0 or #actionId > 32 then
		return
	end
	if not ACTIONS[actionId :: string] then
		return
	end
	local now = os.clock()
	local previous = lastUse[player.UserId]
	if previous ~= nil and (now - previous) < COOLDOWN_SECONDS then
		return
	end
	lastUse[player.UserId] = now
	-- PARTIAL: also check, on the server, that this player is responsible for the target
	-- and that the current game state allows the action (alive, phase, ownership).
	-- Recheck after any yield before applying the effect.
end

requestAction.OnServerEvent:Connect(onRequest)
Players.PlayerRemoving:Connect(function(player: Player)
	lastUse[player.UserId] = nil
end)
```

## Result format
Short finding list ordered by severity (Security / Crash / Deprecated / Leak / Style) with file/line, risk, and minimal fix.

## Failure cases
- Reviewing outside Studio hides missing instance hierarchies: verify paths exist or run in Studio / Jest Roblox.
- Legacy places may still intentionally run `LoadDefaultChat` or older scripts until migrated; flag risk instead of blind deletions.

## Sources
- [Roblox: Client-Server Boundary & Security](https://create.roblox.com/docs/scripting/security/client-server-boundary)
- [Roblox: Security Tactics](https://create.roblox.com/docs/scripting/security/security-tactics)
- [Roblox Engine API: task library](https://create.roblox.com/docs/reference/engine/libraries/task)
- [Roblox Engine API: RobloxGlobals](https://create.roblox.com/docs/reference/engine/globals/RobloxGlobals)
- [Roblox: Luau Type Checking](https://create.roblox.com/docs/luau/type-checking)
- https://create.roblox.com/docs/cloud-services/data-stores/best-practices
- https://create.roblox.com/docs/cloud-services/data-stores/versioning-listing-and-caching
- https://github.com/luau-lang/luau
- https://kampfkarren.github.io/selene/roblox.html
- https://github.com/JohnnyMorganz/StyLua
