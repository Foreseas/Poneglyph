# Detect Roblox remote probing with honeypots: background

## What the docs say
- A honeypot is a `RemoteEvent` or `RemoteFunction` that appears legitimate but is never used by any legitimate client script. Any traffic it receives must come from a client meddling with remotes, so it is a very high-confidence signal.
- Best immediate action according to the guide: log the incident and kick the player from the session.
- Directional variant: design remotes for client → server or server → client only. Names need not reveal the direction, but the server tracks it. A client firing a server → client remote is a reliable detection.
- Detection supplements validation and rate limiting; it does not replace them. The server decides, harm is prevented first, and responses should be proportional and reversible.

## Design notes
| Topic | Guidance |
|---|---|
| Naming | Plausible gameplay names that fit the game; avoid names of real remotes |
| Placement | `ReplicatedStorage`, like normal remotes |
| Client code | No references from `LocalScript`s or shared modules; grep before release |
| Response | Log with user id and remote name; kick, or add suspicion points if using a ladder |
| Kick message | Neutral; do not reveal which check fired |
| Cleanup | Clear per-player counters in `Players.PlayerRemoving` |

## False-positive sources
- Debug or test scripts on the client that fire every remote.
- Renamed or retired remotes that older clients still fire.
- Copy-pasted client code that binds a decoy by mistake.

## Result format
A list of decoy remotes (name, class), directional remotes with their allowed direction, the response per hit (log + kick or suspicion points), and log fields.

## Code example (Luau `--!strict`)
```luau
--!strict
-- ServerScriptService/RemoteHoneypots (Script). Defensive detection of remote probing.
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

-- Decoy names that no legitimate client script ever fires. Pick names that fit your game,
-- and never reference these remotes from LocalScripts or shared client modules.
local DECOY_EVENT_NAMES = { "GrantReward", "SetCoins" }
local DECOY_FUNCTION_NAME = "AdminGetData"

-- A remote that the server uses only to send data to clients (server -> client).
local STATE_EVENT_NAME = "RoundStateChanged"

local hits: { [Player]: number } = {}

local function onProbe(player: Player, remoteName: string, reason: string)
	hits[player] = (hits[player] or 0) + 1
	-- Log first so moderators can review the evidence.
	warn(`[honeypot] userId={player.UserId} remote={remoteName} reason={reason} hits={hits[player]}`)
	-- The detection guide recommends logging and kicking from the session.
	player:Kick("Disconnected by server.")
end

local function makeRemote(className: "RemoteEvent" | "RemoteFunction", name: string): Instance
	local existing = ReplicatedStorage:FindFirstChild(name)
	if existing then
		error("Honeypot name collision in ReplicatedStorage: " .. name)
	end
	local remote = Instance.new(className)
	remote.Name = name
	remote.Parent = ReplicatedStorage
	return remote
end

for _, name in DECOY_EVENT_NAMES do
	local decoy = makeRemote("RemoteEvent", name) :: RemoteEvent
	decoy.OnServerEvent:Connect(function(player: Player, ...: unknown)
		onProbe(player, name, "decoy RemoteEvent fired")
	end)
end

local decoyFunction = makeRemote("RemoteFunction", DECOY_FUNCTION_NAME) :: RemoteFunction
decoyFunction.OnServerInvoke = function(player: Player, ...: unknown): unknown
	onProbe(player, DECOY_FUNCTION_NAME, "decoy RemoteFunction invoked")
	return nil
end

-- Direction check: legitimate clients never fire a server -> client remote.
local stateEvent = makeRemote("RemoteEvent", STATE_EVENT_NAME) :: RemoteEvent
stateEvent.OnServerEvent:Connect(function(player: Player, ...: unknown)
	onProbe(player, STATE_EVENT_NAME, "server-to-client RemoteEvent fired by client")
end)

-- Example server -> client use of the directional remote:
Players.PlayerAdded:Connect(function(player: Player)
	stateEvent:FireClient(player, "Waiting")
end)

Players.PlayerRemoving:Connect(function(player: Player)
	hits[player] = nil
end)
```

## Sources
- Roblox Creator Docs, Server-side detection and consequencing: https://create.roblox.com/docs/scripting/security/server-side-detection
- Roblox Creator Docs, Security and cheat mitigation tactics: https://create.roblox.com/docs/scripting/security/security-tactics
