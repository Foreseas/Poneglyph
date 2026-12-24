# Architecture that survives contact with players

## What lives where

| Concern | Server | Client | Shared |
| --- | --- | --- | --- |
| Player profile and currency | Owns, validates, saves | Displays; requests actions | Schema and pure rules |
| Shop offers | Validates ownership and applies reward | Renders catalog and buttons | Item definitions |
| Combat damage | Rolls and applies authoritative results | Input, aim, hit prediction, effects | Range and cooldown constants |
| Round or match | Owns state and transitions | Shows timers and transitions | State names and config |
| Camera, audio, animations | Not authoritative by default | Owns presentation | Asset identifiers |
| Physical movement | Default Humanoid replication or ownership policy | Local input and prediction | Movement config |

`leaderstats` is a display convenience, not the authoritative store. Keep the real
currency, inventory, and progress in server-owned player data and derive the displayed
values from it.

## A small project tree

```text
src/
  ServerScriptService/
    Bootstrap.server.lua
    Services/
      PlayerDataService.lua
      EconomyService.lua
      CombatService.lua
    Net/
      RemoteRouter.lua
  ReplicatedStorage/
    Shared/
      Types.lua
      Config.lua
      Rules/
    Net/
      Remotes.model.json
      RemoteNames.lua
  StarterPlayer/StarterPlayerScripts/
    ClientBootstrap.client.lua
    Controllers/
      HudController.lua
      ShopController.lua
      CombatController.lua
  StarterGui/
    Hud/
    Shop/
```

This is a shape, not a required folder spelling. The important properties are one
entry point per side, one domain per service, shared code with no hidden side effects,
and a single place that defines remote names and payload types.

## Service shape

A server service should be constructible and startable:

```lua
--!strict
local EconomyService = {}
EconomyService.__index = EconomyService

export type EconomyService = typeof(setmetatable({} :: {
	_profiles: any,
	_coinsChanged: any,
}, EconomyService))

function EconomyService.new(profiles): EconomyService
	return setmetatable({ _profiles = profiles, _coinsChanged = nil }, EconomyService)
end

function EconomyService:start()
	-- connect to signals here; constructors should not yield
end

function EconomyService:grant(player: Player, amount: number): boolean
	if amount <= 0 or amount % 1 ~= 0 then
		return false
	end
	-- validate current profile, mutate, emit change, then schedule a save
	return true
end

return EconomyService
```

The exact class idiom can differ. Favor explicit dependencies passed to `new`, an
`init`/`start` split so constructors can run before event handlers are connected, and
methods that either succeed with a result or return `false, reason`. Avoid singleton
state reached through deep `game:GetService(...)` paths inside leaf logic.

## Player and character lifecycle

1. Connect `Players.PlayerAdded` and `PlayerRemoving` before starting dependent services.
2. For each player already in `Players:GetPlayers()` at server start, run the same add
   path (`task.spawn` it if the path yields).
3. Load persistent data once, then mark the profile ready. Queue or reject actions that
   need data until then.
4. On every `CharacterAdded`, wait for `Humanoid` and `HumanoidRootPart`, apply
   server-authoritative stats, and connect character-scoped events.
5. On `CharacterRemoving`, disconnect character-scoped connections. Do not assume the
   engine destroys `Player` and character instances promptly; it does not by default.
6. On `PlayerRemoving`, stop loops, disconnect player-scoped connections, remove entries
   from per-player tables, release data locks, and save.
7. On `BindToClose`, release remaining profiles in parallel and wait for them; the
   callback has a 30-second limit.

If streaming is enabled, client scripts must tolerate `Workspace` instances arriving
late or leaving. `WaitForChild` at a well-defined point is appropriate. Polling every
frame is not. Use `ModelStreamingMode`, `Player:RequestStreamAroundAsync`, or a
replication focus when a specific model must be present; reserve `Persistent` for rare
cases.

## What open-source games show

- **RENTED** (`ReRand/RENTED_old_rbx`, v2, unfinished). A real first-person horror game
  kept as a Rojo project. Its tree separates `arc/Game` content (StarterGui, StarterPlayer,
  Workspace map and modules) from scripts, and includes small focused modules such as
  camera shake, crouch/sprint state, a loader GUI, and shared value access. Good example
  of a feature-oriented Rojo layout and keeping presentation in client scripts. Do not
  treat it as a complete production template.
- **Imperium** (`Skekdog/Imperium`). A shipped Monopoly-style game whose README calls the
  code rough and admits it was open-sourced on a whim. Still useful for concrete
  patterns: a server round/participant model with turn ownership and cleanup; a pure,
  shared trade validator; typed client views; a UI manager with gamepad selection; and
  ProfileService-based data with `Reconcile`, `AddUserId`, `ListenToRelease`, and
  `Release` on failed join. Borrow the boundaries, not every implementation.
- **Simple Roblox Game** (`thegamerbay/simple-roblox-game`). A teaching starter that
  separates pure `Logic` functions from Roblox-side effects, uses `--!strict`, module
  specs with TestEZ, Trove cleanup for spawned coins, and client-side coin animation
  driven by `CollectionService` tags. Its README documents the full Rojo/Aftman/Wally/CI
  toolchain. Its save code is intentionally simple (`SetAsync`, no session lock), so do
  not copy it as production persistence.
- **Roblox Obby Tutorial** (`rumantic/roblox-obby-tutorial`). A complete six-world obby
  in a few plain Luau scripts. It demonstrates server-owned checkpoints and unlocks,
  a server-validated world-select remote, and client animation of moving platforms
  derived from `workspace:GetServerTimeNow()` so all players see the same motion. It
  deliberately uses one script per side and a simple `SetAsync` save, and its fall check
  loops over all players on `Heartbeat`; split such loops as the game grows.

## Common architecture failures

- Putting authoritative currency, damage, or inventory in a `LocalScript`.
- One remote that accepts an arbitrary action string and performs arbitrary changes.
- Services that require each other in cycles, or leaf rule modules that yield.
- Creating a new `RemoteEvent` per player or per object instead of one named contract.
- Saving defaults after a failed load, overwriting the player's real progress.
- Leaving `PlayerAdded` handlers that only catch joins after the handler runs.
- Forgetting that `CharacterAdded` fires again on every respawn.
- Treating `ReplicatedStorage` as a dumping ground; every client downloads all of it.
- Listening on `Heartbeat` for work that only changes on an event.

## Related skills

Use `write-roblox-luau` for typing and scheduling idioms, `network-roblox-clients`
for remote contracts and validation, `persist-roblox-player-data` for session locking,
`design-roblox-ui` for client UI, and `optimize-roblox-performance` when profiling.
