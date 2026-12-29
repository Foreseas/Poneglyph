---
name: detect-roblox-remote-probing-with-honeypots
description: "use this when adding defensive honeypot remotes to a Roblox game to detect clients that probe or fire RemoteEvents and RemoteFunctions they should never use — decoy RemoteEvents/RemoteFunctions that no legitimate LocalScript fires, direction checks on server-to-client remotes, logging, and kicking or feeding a suspicion score (Honeypot, Köder-Remote, RemoteEvent Absicherung, Remote Spy erkennen, Anti-Cheat, Roblox)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator-docs checked 2026-12-25: scripting/security/server-side-detection (Honeypots section, philosophy, consequence ladder), scripting/security/security-tactics; RemoteEvent/RemoteFunction/Player:Kick signatures cross-checked against local globalTypes.d.luau and luau-lsp analyze. 2026-12-29: short example uses a decoy name that is disabled on a name collision and reports each player once."
  not-checked: "code was not run in Roblox Studio; Luau syntax checked locally with luau-compile; decoy names are examples and must be checked against the game's own remotes"
  resources: "references/background.md"
  tags: "roblox, anti-cheat, honeypot, remoteevent, remotefunction, server-side-detection, security, luau"
  example-task: "Add two decoy remotes and a direction check on a server-to-client RemoteEvent to a Roblox game, log every hit with the user id, and kick the probing client from the session."
---
# Detect Roblox remote probing with honeypots

## When to use / not
- Use when you want a high-confidence server-side signal that a client is probing or firing remotes outside normal gameplay.
- Use as a supplement to validation and rate limiting, feeding logs or a suspicion score.
- Not for validating arguments of legitimate remotes (see `validate-roblox-remote-events-on-the-server`) or choosing remote types (see `choose-roblox-remotes-events-functions-unreliable`).
- Not for deciding escalating punishments across many detection kinds (see `respond-to-roblox-exploit-detections-proportionally`).
- Never reference decoy remotes from client code, and never use honeypots to collect data beyond what moderation needs.

## Steps
1. **Create decoy remotes:** add a `RemoteEvent` or `RemoteFunction` in `ReplicatedStorage` with a plausible name that no legitimate client script ever fires. Because no normal player should fire it, any traffic on it is a very high-confidence signal of client meddling.
2. **Keep decoys out of client code:** never call `FireServer` or `InvokeServer` on them from `LocalScript`s or shared client modules; search the codebase for the decoy names before release.
3. **Handle hits on the server:** connect `OnServerEvent` (or set `OnServerInvoke`) and log the incident with the sending `Player`, the remote name and a timestamp or reason. The detection guide names logging and kicking the player from the session as the best immediate action.
4. **Add direction checks:** give remotes fixed directions. If a client fires a remote meant only for server → client traffic, `OnServerEvent` on the server is a reliable detection, because legitimate gameplay never sends in the wrong direction.
5. **Return safely from decoy functions:** a decoy `RemoteFunction` handler should return `nil` after logging; never compute or expose data for it.
6. **Clean up per-player state** in `Players.PlayerRemoving`.
7. **Combine with proportionality:** honeypots supplement validation and rate limiting. If you prefer not to kick on the first hit, or want to correlate with other signals, add suspicion points and follow the consequence ladder instead.
8. **Review logs for false positives:** a hit caused by your own client code (e.g. a debug script or a renamed remote still used by old clients) is a bug, not a cheater.

## Pitfalls
- A legitimate `LocalScript` firing the decoy, e.g. leftover debug code — kicks honest players.
- Old client versions from before a remote was renamed or retired — can look like probing; retire names carefully.
- Treating honeypots as the main defense — they only catch clients that touch the decoys; server validation remains primary.
- Putting detection details into the kick message — teaches probers what was detected.
- Using `RemoteFunction:InvokeClient` anywhere in the detection path — a client can stall or error the server call.

```luau
--!strict
-- Server Script: decoy remote that no legitimate client fires
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local decoy = Instance.new("RemoteEvent")
decoy.Name = "HoneypotDecoyDoNotUse" -- must not match any real remote; check all names before publishing
if ReplicatedStorage:FindFirstChild(decoy.Name) then
	decoy:Destroy()
	warn("[honeypot] name already used; decoy disabled")
	return
end
decoy.Parent = ReplicatedStorage
local reported: { [Player]: boolean } = {}
decoy.OnServerEvent:Connect(function(player: Player)
	if reported[player] then
		return
	end
	reported[player] = true
	warn(`[honeypot] userId={player.UserId} fired decoy {decoy.Name}`)
	player:Kick("Disconnected by server.")
end)
game:GetService("Players").PlayerRemoving:Connect(function(player: Player)
	reported[player] = nil
end)
```

Background, full code example and sources: [references/background.md](references/background.md).
