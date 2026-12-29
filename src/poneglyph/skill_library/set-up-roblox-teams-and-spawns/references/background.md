# Set up Roblox teams and spawns — Background

## Teams
The `Teams` service holds `Team` objects; a Team's only valid parent is the Teams service. Built-in behavior:
- A team member's name above the character is colored with `Team.TeamColor`.
- Changing `Player.TeamColor` switches `Player.Team` to the team with that color.
- The default player list groups players by team.
- When `Player.Neutral` becomes true, the Team reference says `Player.Team` and `Player.TeamColor` stay unchanged, the Player reference says `Team` will be `nil` and `TeamColor` white, and the spawn-and-respawn tutorial says `Team` is reset to nil. Do not rely on either side effect: when leaving a team, set `player.Team = nil` and `player.Neutral = true`.
- Joining players go to the auto-assignable team with the fewest players; otherwise `Player.Neutral` is true.
- `Team:GetPlayers()` returns players whose `Player.Team` equals the team and whose `Neutral` is false.

Optional behavior in your own code: prevent friendly fire, restrict doors to teams, rebalance teams.

The Player reference describes `Player.Team` as a reference to a Team, or nil if the player is not on a team or has an invalid TeamColor. Setting it fires `Team.PlayerAdded`; unsetting fires `Team.PlayerRemoved`. Because of the conflict above, authorize on the server with `player.Neutral == false and player.Team == expectedTeam`.

## SpawnLocations
- `Neutral` false: only players with matching `Player.TeamColor` respawn above it. `Neutral` true: any player can spawn there.
- Several eligible spawns: a random one is chosen. Players may still spawn on top of each other.
- Studio creates a team for a non-neutral SpawnLocation added in Studio if none exists; not for scripted spawns or later property changes.
- `AllowTeamChangeOnTouch`: touching the spawn changes the player's team to the spawn's team (checkpoint use). Only the first team should be auto-assignable in that setup.
- `Enabled` false: players cannot spawn there and AllowTeamChangeOnTouch is disabled; Touched still fires.
- `Duration`: ForceField seconds for characters spawning there; default 10; 0 means no ForceField. ForceFields protect only from Explosions and weapons using `Humanoid:TakeDamage()` or checking for a ForceField.

## Respawning
- `Players.RespawnTime`: seconds until respawn when `CharacterAutoLoads` is true; default 5.0.
- `Players.CharacterAutoLoads`: default true. If false, characters spawn only after `Player:LoadCharacterAsync()`, including when players join.
- `Player.RespawnLocation`: SpawnLocation that must be in Workspace and be neutral or match the player's TeamColor.

## Combined setup example (`--!strict`)

```luau
--!strict
-- One Script in ServerScriptService: teams, then spawns, then players.
local Players = game:GetService("Players")
local Teams = game:GetService("Teams")
local Workspace = game:GetService("Workspace")
Players.RespawnTime = 3

local function setupTeam(name: string, color: BrickColor): Team
	local found = Teams:FindFirstChild(name)
	local team: Team
	if found == nil then
		team = Instance.new("Team")
	elseif found:IsA("Team") then
		team = found
	else
		error(name .. " exists but is not a Team")
	end
	for _, other in Teams:GetTeams() do
		if other ~= team and other.TeamColor == color then error("TeamColor already used by " .. other.Name) end
	end
	team.Name = name
	team.TeamColor = color
	team.AutoAssignable = false
	team.Parent = Teams
	return team
end

local function lockSpawn(spawnName: string, team: Team)
	local spawn = Workspace:FindFirstChild(spawnName)
	if not spawn or not spawn:IsA("SpawnLocation") then error("missing SpawnLocation " .. spawnName) end
	spawn.Neutral = false
	spawn.TeamColor = team.TeamColor
	spawn.Duration = 5
	spawn.Enabled = true
end

local red = setupTeam("Red", BrickColor.new("Bright red"))
local blue = setupTeam("Blue", BrickColor.new("Bright blue"))
lockSpawn("RedSpawn", red)
lockSpawn("BlueSpawn", blue)

local assigned: { [Player]: boolean } = {}
local function assign(player: Player)
	if assigned[player] then return end
	assigned[player] = true
	player.Team = if #red:GetPlayers() <= #blue:GetPlayers() then red else blue
	player.Neutral = false
	-- Example: a character that spawned before assignment is moved to its team spawn.
	if player.Character then task.spawn(function() player:LoadCharacterAsync() end) end
end
Players.PlayerAdded:Connect(assign)
Players.PlayerRemoving:Connect(function(player: Player) assigned[player] = nil end)
for _, player in Players:GetPlayers() do assign(player) end
```

## Sources
- https://create.roblox.com/docs/players/teams
- https://create.roblox.com/docs/reference/engine/classes/Team
- https://create.roblox.com/docs/reference/engine/classes/Teams
- https://create.roblox.com/docs/reference/engine/classes/SpawnLocation
- https://create.roblox.com/docs/reference/engine/classes/Players
- https://create.roblox.com/docs/reference/engine/classes/Player
- https://create.roblox.com/docs/tutorials/curriculums/gameplay-scripting/spawn-respawn
