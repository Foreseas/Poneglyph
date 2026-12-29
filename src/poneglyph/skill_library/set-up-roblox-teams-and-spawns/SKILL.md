---
name: set-up-roblox-teams-and-spawns
description: "use this when dividing Roblox players into teams and controlling where they spawn or respawn — creating Team objects in the Teams service with TeamColor and AutoAssignable, assigning players with Player.Team, locking SpawnLocations to a team with Neutral and TeamColor, spawn protection with SpawnLocation.Duration and ForceField, respawn timing with Players.RespawnTime, manual respawn with CharacterAutoLoads and LoadCharacterAsync, and Player.RespawnLocation (Teams, Team erstellen, Spawnpunkt, Respawn, Wiederbeleben, Spawnschutz, Teamfarbe)."
metadata:
  version: "1.0.1"
  status: "partial"
  basis: "Roblox live creator docs opened 2026-12-27 (markdown versions, HTTP 200): players/teams (adding teams, auto-assign to team with fewest members, AutoAssignable, Player.Team assignment, team spawns with Neutral false and matching TeamColor, TeamColor differs from BrickColor/Color), reference/engine/classes/Team (built-in behavior, Neutral does not change Team, GetPlayers requires Neutral false), reference/engine/classes/Teams, reference/engine/classes/SpawnLocation (spawning rules, random eligible spawn, Studio auto-creates team, Duration default 10 and ForceField limits, Enabled), reference/engine/classes/Players (RespawnTime default 5.0, CharacterAutoLoads default true and LoadCharacterAsync), reference/engine/classes/Player (Player.Team nil, RespawnLocation criteria), tutorials spawn-respawn (Player.Neutral true resets Player.Team to nil: contradicts Team reference). 2026-12-29: players/teams, the spawn-and-respawn tutorial and the Team and Player references (creator-docs c8bbcdb)."
  not-checked: "code was not run in Roblox Studio; Luau syntax and types checked locally with luau-compile and luau-lsp analyze; team assignment, spawn choice and respawn timing were not tried in Studio"
  resources: "references/background.md"
  tags: "roblox, teams, spawnlocation, respawn, forcefield, respawntime, characterautoloads"
  example-task: "In a Roblox game, create a red and a blue team, spawn each team at its own SpawnLocation, and make players respawn after a fixed delay."
---
# Set up Roblox teams and spawns

## When to use / not
- Use when players should be split into teams with team colors, team spawn points, spawn protection or a custom respawn delay.
- Use when players spawn at the wrong team's spawn, respawn too quickly, or should not respawn until a round ends.
- Not for building a full round loop with intermissions and scoring.
- Not for teleporting players between places or reserved servers.
- Never rely on team membership alone to protect team-only actions; check the team on the server when a player triggers something.

## Steps
1. **Create teams:** by default no teams exist. Insert `Team` objects under the `Teams` service, set each `Name` and a unique `TeamColor`. Team members get their name colored in `TeamColor`, and the default player list groups players by team.
2. **Know auto-assignment:** a joining player is allocated to the team with `AutoAssignable` true that has the fewest players; if no such team exists, `Player.Neutral` becomes true. For manual teams, uncheck `AutoAssignable` and set `player.Team` to the `Team` object, for example `Teams["Blue Team"]`. To remove a player from a team, do both: `player.Team = nil` and `player.Neutral = true`. For server-side permission checks, require `player.Neutral == false and player.Team == expectedTeam` (see Pitfalls).
3. **Lock spawns to teams:** `SpawnLocation`s are neutral by default. Set `Neutral` to false and `TeamColor` to the team's `TeamColor`; then only players with the matching `Player.TeamColor` spawn there. `SpawnLocation.TeamColor` is not the visual `BrickColor` or `Color`. If several eligible spawns exist, one is chosen at random.
4. **Set up teams manually:** adding a non-neutral SpawnLocation in Studio creates a matching team if none exists, but this does not happen for spawns created by scripts or changed later.
   For manual setup, put everything in one initialization step: configure teams (unique colors, `AutoAssignable = false`, also on existing teams), then bind and enable spawns, then assign players already present and those who join, once each. Report missing objects as errors.
5. **Spawn protection:** `SpawnLocation.Duration` is how long a `ForceField` protects a spawning character; default 10 seconds, and 0 creates none. ForceFields only protect against `Explosion`s and weapons that use `Humanoid:TakeDamage()` or otherwise check for a ForceField.
6. **Respawn timing:** `Players.RespawnTime` is the respawn delay in seconds while `CharacterAutoLoads` is true; it defaults to 5.0 seconds. With `CharacterAutoLoads` false, characters do not spawn until `Player:LoadCharacterAsync()` is called, including on join.
7. **Specific respawn point:** `Player.RespawnLocation` makes a player respawn at one SpawnLocation, which must be a descendant of Workspace and either neutral or match the player's `TeamColor`. `SpawnLocation.Enabled = false` stops players from spawning there.

## Pitfalls
- Setting the visual color of a spawn instead of `SpawnLocation.TeamColor`.
- Expecting ForceFields to block damage that does not use `TakeDamage()` or check for a ForceField.
- Setting `CharacterAutoLoads` to false and never calling `LoadCharacterAsync()`, so nobody spawns.
- Relying on side effects of `Player.Neutral = true`. The Team reference says it does not change `Player.Team` or `Player.TeamColor`; the Player reference says `Team` will be `nil` and `TeamColor` white; the spawn-and-respawn tutorial says `Team` resets to nil. Assume neither behavior and use the stricter approach: set both properties yourself and check both.
- Counting team members with `Team:GetPlayers()`, which only includes players whose `Player.Team` is the team and whose `Neutral` is false.

Initialize everything from one server script; see the code example in the background file.

Background, code example and sources: [references/background.md](references/background.md).
