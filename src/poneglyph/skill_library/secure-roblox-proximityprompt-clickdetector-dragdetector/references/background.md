# Secure Roblox ProximityPrompt, ClickDetector, and DragDetector: background

## Result format
An interaction hardening checklist mapping each world interaction instance to its server-side guards: alive check, max distance + lag buffer, per-player/per-object cooldown, atomic claimed flag, and (for `DragDetector`) `PermissionPolicy` + `SetPermissionPolicyFunction`.

## Code example (Luau `--!strict`)
Keep `Target` in your server state so that `claimed` survives a rebind. The docs do not say how an in-progress drag reacts when `Enabled` is cleared, so test that in Studio and also recheck ownership in any `DragContinue` or `DragEnd` handler.

```luau
--!strict
-- ServerScriptService module. Requires anchored or server-owned interaction parts.
local Players = game:GetService("Players")

local LAG_BUFFER = 4 -- example value in studs; tune for your game
local HOLD_SLACK = 0.25 -- example value in seconds

type Target = {
	locked: boolean,
	claimed: boolean, -- kept in state that outlives any binding
	canUse: (Player) -> boolean, -- permission check; must not yield
	positionPlausible: (Player) -> boolean,
}

local bound: { [Instance]: boolean } = {}
local perPlayer: { [Player]: { [Instance]: () -> () } } = {}
Players.PlayerRemoving:Connect(function(player: Player)
	local cleanups = perPlayer[player]
	perPlayer[player] = nil
	if cleanups then
		for _, fn in cleanups do fn() end
	end
end)

local function isAliveWithinRange(player: Player, part: BasePart, maxDistance: number): boolean
	local character = player.Character
	if not character then return false end
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart")
	if not humanoid or humanoid.Health <= 0 or not root or not root:IsA("BasePart") then return false end
	return (root.Position - part.Position).Magnitude <= maxDistance + LAG_BUFFER
end

-- One-time prompt. grant may yield; return "noEffect" only when nothing was granted.
local function bindSecurePrompt(prompt: ProximityPrompt, part: BasePart, target: Target,
	cooldownSec: number, grant: (Player) -> string): () -> ()
	assert(not bound[prompt], "prompt already bound")
	bound[prompt] = true
	local lastAt: { [Player]: number } = {}
	local holdStart: { [Player]: number } = {}
	local holdEnd: { [Player]: number } = {}
	local conns: { RBXScriptConnection } = {}

	local function forget(player: Player)
		lastAt[player], holdStart[player], holdEnd[player] = nil, nil, nil
		local c = perPlayer[player]
		if c then c[prompt] = nil end
	end
	local function track(player: Player)
		perPlayer[player] = perPlayer[player] or {}
		perPlayer[player][prompt] = function() forget(player) end
	end
	local function allowed(player: Player): boolean
		return prompt.Enabled and not target.locked and not target.claimed
			and isAliveWithinRange(player, part, prompt.MaxActivationDistance)
			and target.positionPlausible(player) and target.canUse(player)
	end

	table.insert(conns, prompt.PromptButtonHoldBegan:Connect(function(player: Player)
		if not allowed(player) then forget(player); return end
		holdStart[player], holdEnd[player] = os.clock(), nil
		track(player)
	end))
	table.insert(conns, prompt.PromptButtonHoldEnded:Connect(function(player: Player)
		if holdStart[player] and not holdEnd[player] then holdEnd[player] = os.clock() end
	end))
	table.insert(conns, prompt.Triggered:Connect(function(player: Player)
		local now = os.clock()
		local started, ended = holdStart[player], holdEnd[player]
		holdStart[player], holdEnd[player] = nil, nil
		if not allowed(player) then return end
		if prompt.HoldDuration > 0 then
			if not started then return end
			if ended and now - ended > HOLD_SLACK then return end
			if (ended or now) - started < prompt.HoldDuration - HOLD_SLACK then return end
		end
		local last = lastAt[player]
		if last and now - last < cooldownSec then return end
		lastAt[player] = now
		track(player)

		target.claimed = true -- reserve before any yield
		local ok, result = pcall(grant, player)
		if ok and result == "noEffect" then
			target.claimed = false
		elseif not ok then
			warn("grant outcome unknown; claim stays reserved")
		end
	end))

	local function cleanup()
		if not bound[prompt] then return end
		bound[prompt] = nil
		for _, c in conns do c:Disconnect() end
		for player in perPlayer do forget(player) end
	end
	table.insert(conns, part.Destroying:Connect(cleanup))
	return cleanup
end

type DragState = { ownerId: number?, locked: boolean }

local function bindSecureDrag(drag: DragDetector, model: Instance, state: DragState)
	drag.RunLocally = false -- server-side drag events require this
	drag.PermissionPolicy = Enum.DragDetectorPermissionPolicy.Scriptable
	drag:SetPermissionPolicyFunction(function(player: Player, part: Instance): boolean
		if state.locked or state.ownerId == nil or player.UserId ~= state.ownerId then return false end
		if not part:IsA("BasePart") or (part ~= model and not part:IsDescendantOf(model)) then return false end
		return isAliveWithinRange(player, part, drag.MaxActivationDistance)
	end)
	-- Disables the detector; the caller re-enables it once any old drag has ended.
	return function(newOwnerId: number?)
		drag.Enabled = false
		state.ownerId = newOwnerId
	end
end

return { bindSecurePrompt = bindSecurePrompt, bindSecureDrag = bindSecureDrag }
```

## Additional ClickDetector note
Apply the same server-side guards (alive and distance, lock state, permission, cooldown, claim) to both `ClickDetector.MouseClick` and `ClickDetector.RightMouseClick`, using `detector.MaxActivationDistance` plus your own buffer. The docs state the server runs no checks for these events. `DragDetector` inherits from `ClickDetector`, so its inherited click events need the same guards.

## Sources
- Roblox Creator Docs, Security tactics and cheat mitigation (client-server boundary): https://create.roblox.com/docs/scripting/security/client-server-boundary
- Roblox Engine API Reference, ProximityPrompt: https://create.roblox.com/docs/reference/engine/classes/ProximityPrompt
- Roblox Engine API Reference, DragDetector: https://create.roblox.com/docs/reference/engine/classes/DragDetector
- https://create.roblox.com/docs/reference/engine/classes/ClickDetector
- https://create.roblox.com/docs/reference/engine/classes/Instance
