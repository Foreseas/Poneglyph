# Idioms, types, and lifecycle examples

## Strict module skeleton

```luau
--!strict
local Players = game:GetService("Players")

export type PlayerStatsData = {
	coins: number,
	level: number,
}

local PlayerStats = {}
PlayerStats.__index = PlayerStats

export type PlayerStats = typeof(setmetatable({} :: {
	_player: Player,
	_data: PlayerStatsData,
	_connections: { RBXScriptConnection },
}, PlayerStats))

function PlayerStats.new(player: Player, data: PlayerStatsData): PlayerStats
	local self = setmetatable({
		_player = player,
		_data = data,
		_connections = {},
	}, PlayerStats)
	return self
end

function PlayerStats:addCoins(amount: number): boolean
	if amount <= 0 or amount % 1 ~= 0 then
		return false
	end

	self._data.coins += amount
	return true
end

function PlayerStats:destroy()
	for _, connection in self._connections do
		connection:Disconnect()
	end
	table.clear(self._connections)
end

return PlayerStats
```

The type/constructor split is a common Luau class idiom. Export the instance type for
callers, keep fields private by convention (leading underscore), and give the object
an explicit `destroy`. The exact style (metatables, plain tables, or a framework) can
follow the project; the API and ownership should not be implicit.

## Narrowing instead of casting

```luau
local function getRoot(player: Player): BasePart?
	local character = player.Character
	if not character then
		return nil
	end

	local root = character:FindFirstChild("HumanoidRootPart")
	if not root or not root:IsA("BasePart") then
		return nil
	end

	return root
end
```

Assigning the property to a local keeps the narrowing stable. `IsA` both checks the
runtime class and narrows the type. Do not write `player.Character.HumanoidRootPart`
and assume the character exists just because the player exists.

For literals and options, a union is self-documenting:

```luau
type PurchaseResult =
	{ ok: true, balance: number }
	| { ok: false, reason: "insufficient" | "not_for_sale" | "invalid_quantity" }
```

At a remote boundary, parse the unknown payload at the top of the handler and return
an explicit rejection. The `any` that arrives over the wire proves nothing about
runtime values.

## Task scheduling: choose the right tool

| Need | Use | Note |
| --- | --- | --- |
| Yield for a duration | `task.wait(seconds)` | Not a timer guarantee; use monotonic checks when exact elapsed time matters. |
| Start now, possibly yielding | `task.spawn(fn, ...)` | Begins immediately through the scheduler; errors are not automatically propagated to the caller. |
| Run after current resume point | `task.defer(fn, ...)` | Often preferable when ordering with the rest of the current callback matters. |
| Run later | `task.delay(seconds, fn, ...)` | Cancel the returned thread with `task.cancel` when the owner is destroyed. |
| Cancel a scheduled thread | `task.cancel(thread)` | Check the thread is still alive if the result is uncertain. |

Legacy `wait`, `spawn`, and `delay` still appear in old code but the task library is
the modern API. Do not use `while true do task.wait() end` to poll state that has a
change signal.

For cross-client synchronization, derive motion from a common clock:

```luau
local RunService = game:GetService("RunService")
local serverNow = workspace:GetServerTimeNow()
local phase = (serverNow - startTime) % period
```

This is the obby tutorial's key idea: moving platforms and hammers are animated
locally on each client from `workspace:GetServerTimeNow()`, so all players see the
same position without the server tweening and replicating the part each frame. Use
an event or the render step only for the local visual update.

## Connection ownership

```luau
local connections: { RBXScriptConnection } = {}

local function track(connection: RBXScriptConnection)
	table.insert(connections, connection)
end

track(Players.PlayerAdded:Connect(onPlayerAdded))
track(Players.PlayerRemoving:Connect(onPlayerRemoving))

local function stop()
	for _, connection in connections do
		connection:Disconnect()
	end
	table.clear(connections)
end

game:BindToClose(stop)
```

For each player, maintain a separate record containing that player's character
connections and cleanup function. Delete the record in `PlayerRemoving` after
disconnecting. If you use `Workspace.PlayerCharacterDestroyBehavior`, the engine can
destroy character models after a player leaves, but your own player-keyed tables and
callbacks still need cleanup.

Custom cleanup objects:

- store disconnect functions or `RBXScriptConnection`s;
- support `add`/`remove` or a general `addCleanup(fn)`;
- be idempotent;
- destroy in reverse order if order matters.

## Errors and fallible operations

```luau
local DataStoreService = game:GetService("DataStoreService")
local store = DataStoreService:GetDataStore("PlayerData")

local ok, value = pcall(store.GetAsync, store, "User_" .. player.UserId)
if not ok then
	warn("load failed for", player.UserId, value)
	-- mark the profile as failed; do not later save defaults over real data
end
```

`pcall` returns `false, error` on failure and `true, result` on success. Do not
discard the error string; log it, and return a caller-facing reason that is safe to
show. Use `math.isfinite` on numbers from remote input. When handling a `Touched`
event, check that the other part belongs to a character with a live `Humanoid` and
derive the player with `Players:GetPlayerFromCharacter`, rather than trusting any
part's parent.

## Data structures and iteration

- Arrays are 1-based. Use `#array` when it is contiguous; dictionaries may have
  holes, so iterate them with generalized iteration.
- Insert with `table.insert`, remove the last with `table.remove`, and use
  `table.clear` when reusing a table. `table.freeze` prevents accidental mutation of
  shared config; `table.clone` makes a shallow copy.
- Do not mutate a dictionary while iterating it if insertion/removal semantics are
  unclear; collect keys/entries first or iterate a snapshot.
- `table.create(n, value)` can presize a homogeneous array in hot code; measure
  before contorting readability for micro-optimizations.
- For large lookups, prefer a keyed table to repeated linear `table.find` scans.

## Roblox-specific pitfalls

- `Instance` references passed over remotes are copied as objects; tables lose
  metatables, functions become `nil`, and non-string keys become strings. Pass IDs or
  primitive DTOs across the boundary.
- `typeof(x)` is the Roblox-aware type query (`"Instance"`, `"Vector3"`, `"number"`);
  `type(x)` is the Lua-level raw type. Use `IsA` for class checks.
- `character:FindFirstChild("Humanoid")` can return any `Instance`; check `IsA` or
  use `FindFirstChildOfClass`/`FindFirstChildWhichIsA` plus nil handling.
- `WaitForChild` without a timeout can hang a service startup forever. Use it for
  replicated assets at a known point, or supply a timeout and handle absence.
- `RunService.Heartbeat` is per-frame; `BindToRenderStep` is for rendering-adjacent
  work. Do not use either for an infrequent action.
- `os.time()` is seconds since the Unix epoch; `os.clock()` is a process clock for
  benchmark intervals. `time()` is the engine's monotonic game clock; `DateTime` is
  for calendar formatting. Pick the one that matches the job.
