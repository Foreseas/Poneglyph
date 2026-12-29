# Detect Roblox movement cheats on the server: background

## Notes
Roblox notes that simple distance-over-time checks may suffice for competitive shooters but fail in physics-heavy games with vehicles or flight, and that basic heuristics can flag innocent players with unstable connections. Server authority requires Workspace.AuthorityMode = Enum.AuthorityMode.Server, which sets related properties, including StreamingEnabled. BanAsync bans across the universe by default and can propagate to suspected alternate accounts.

## Example
```lua
--!strict
-- ServerScriptService/MovementGuard.server.luau
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local SAMPLE_INTERVAL = 0.5 -- seconds, example
local BASE_SPEED = 16 -- server-side walk speed; never trust the Humanoid's WalkSpeed
local TOLERANCE = 1.2 -- example
local BURST_SECONDS = 1.5 -- stored allowance for latency bursts, example
local TELEPORT_DISTANCE = 150 -- studs in one sample beyond the allowance, example
local FLAG_SCORE = 3 -- example
local MAX_EXEMPT = 3 -- seconds, example
local MAP_LIMIT = 5000 -- studs, example
local WORLD_CENTER = Vector3.zero

type State = {
	char: Model, last: Vector3, at: number, budget: number,
	score: number, exemptUntil: number, boost: number, boostUntil: number,
}
local states: { [Player]: State } = {}

local function plausible(v: Vector3): boolean
	-- NaN and infinite components fail this comparison
	return (v - WORLD_CENTER).Magnitude <= MAP_LIMIT
end

local function parts(player: Player): (Model?, BasePart?, Humanoid?)
	local char = player.Character
	if not char then return nil, nil, nil end
	return char, char:FindFirstChild("HumanoidRootPart") :: BasePart?, char:FindFirstChildOfClass("Humanoid")
end

local function stateFor(player: Player, char: Model, root: BasePart): State?
	local s = states[player]
	if s and s.char == char then return s end -- boosts and exemptions belong to one character
	if not plausible(root.Position) then return nil end
	local fresh: State = { char = char, last = root.Position, at = os.clock(), budget = BASE_SPEED * BURST_SECONDS,
		score = if s then s.score else 0, exemptUntil = 0, boost = 0, boostUntil = 0 }
	states[player] = fresh
	return fresh
end

local function liveState(player: Player): State?
	local char, root = parts(player)
	return if char and root then stateFor(player, char, root) else nil
end

local function validTime(t: any, cap: number): number?
	return if typeof(t) == "number" and t > 0 and t < math.huge then math.min(t, cap) else nil
end

-- Server-only API. Prefer calling it before moving the character.
local bindable = Instance.new("BindableFunction")
bindable.Name = "MovementGuard"
bindable.OnInvoke = function(op: string, player: Player, value: any, seconds: any): boolean
	local s = liveState(player)
	if not s then return false end
	local now = os.clock()
	if op == "teleported" and typeof(value) == "Vector3" and plausible(value) then
		s.last, s.at = value, now -- resume from the allowed destination
		s.exemptUntil = now + (validTime(seconds, MAX_EXEMPT) or 1)
		return true
	elseif op == "boost" and typeof(value) == "number" and value > 0 and value < math.huge then
		local t = validTime(seconds, 60)
		if not t then return false end
		s.boost, s.boostUntil = value, now + t
		return true
	elseif op == "endBoost" then
		s.boostUntil = 0
		return true
	end
	return false
end
bindable.Parent = game:GetService("ServerScriptService")

local function check(player: Player)
	local char, root, hum = parts(player)
	if not (char and root and hum) or hum.Health <= 0 then return end
	local s = stateFor(player, char, root)
	if not s then return end
	local now = os.clock()
	local elapsed = now - s.at
	local speed = BASE_SPEED * TOLERANCE
	if now < s.boostUntil then speed = math.max(speed, s.boost * TOLERANCE) end
	local pos = root.Position

	if now < s.exemptUntil then
		s.at = now -- keep the destination until stale updates have settled
		return
	end
	s.budget = math.min(s.budget + speed * elapsed, speed * BURST_SECONDS)
	s.at = now

	local delta = pos - s.last
	local dist = Vector3.new(delta.X, 0, delta.Z).Magnitude
	if plausible(pos) and dist <= s.budget then
		s.budget -= dist
		s.last = pos
		s.score = math.max(0, s.score - 0.25)
		return
	end
	local clearJump = not plausible(pos) or dist > s.budget + TELEPORT_DISTANCE
	s.score += if clearJump then 2 else 1
	warn(if clearJump then "disallowed jump" else "sustained speed", player.UserId)
	char:PivotTo(root.CFrame.Rotation + s.last) -- rubber-band
	if s.score >= FLAG_SCORE then
		warn("movement suspicion", player.UserId, s.score) -- log; combine with other signals
		s.score = 0
	end
end

local acc = 0
RunService.Heartbeat:Connect(function(dt: number)
	acc += dt
	if acc < SAMPLE_INTERVAL then return end
	acc = 0
	for _, player in Players:GetPlayers() do check(player) end
end)

Players.PlayerRemoving:Connect(function(player: Player)
	states[player] = nil
end)
```

Time is measured per player since that player's previous check; the distance budget carries unused allowance across samples. BindableFunction operations: `teleported` (destination Vector3, seconds), `boost` (speed, seconds), `endBoost`.

## Result format
A server monitor with sampling window, tolerance, exemptions, decaying suspicion score, rubber-band mitigation and logging, plus a list of tuned values and test cases (lag simulation, teleports).

## Failure cases
- Honest players rubber-banded on mobile networks: tolerance or window too small.
- Teleporter ability flagged: missing exemption.
- Speed hack not caught: check uses WalkSpeed reported by the client-modified Humanoid without a server cap.
- Fly hack missed: only horizontal checks; add vertical checks for games without flight.

## Sources
- Roblox Creator Docs, Network ownership, movement validation, and physics: https://create.roblox.com/docs/scripting/security/network-ownership
- Roblox Creator Docs, Server-side detection and consequencing: https://create.roblox.com/docs/scripting/security/server-side-detection
- Roblox Creator Docs, Server authority model: https://create.roblox.com/docs/projects/server-authority
- Roblox Engine API, Players (BanAsync): https://create.roblox.com/docs/reference/engine/classes/Players
