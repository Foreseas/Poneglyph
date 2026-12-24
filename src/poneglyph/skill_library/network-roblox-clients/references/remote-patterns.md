# Remote patterns, validation, and replication

## Delivery guarantees at a glance

| Type | Direction | Ordering | Delivery | Yields? | Best for |
| --- | --- | --- | --- | --- | --- |
| `RemoteEvent` | either, all | ordered per direction, across event instances | reliable; excess client messages are delayed, not dropped | no | actions, events, snapshots |
| `RemoteFunction` | either | response order can differ when callbacks yield | reliable; no cross-type ordering with events | yes | occasional request/response |
| `UnreliableRemoteEvent` | either, all | none | may drop in transit, congestion, >1,000 bytes, excess rate, or no handler | no | fast-changing noncritical data |

RemoteEvents queue while no handler is connected, up to a bounded count and memory;
then they drop and log an error. Unreliable events do not queue at all. With a
connected handler, reliable ordering applies to when handlers *start*, not finish: a
yielding handler lets the next message start. Do not share mutable state between
concurrent handlers without an explicit sequencing rule.

RemoteFunctions: calling `InvokeServer` yields one thread; separate threads can call
concurrently, and a yielding callback can return responses out of order. The docs
warn that `InvokeClient` can hang forever if the client never returns, errors if the
client errors/disconnects, and propagates client errors to the server. Use events for
server-to-client requests.

## Remote layout

Prefer a named folder and a small router or one remote per public action:

```text
ReplicatedStorage/
  Net/
    Remotes/
      UseAbility          (RemoteEvent)
      RequestShopPurchase (RemoteEvent, or RemoteFunction if caller needs immediate result)
      PlayerStateChanged  (RemoteEvent)
    RemoteNames.lua
```

The contract for `UseAbility` might be `(abilityId: string, aim: Vector3, seq: number)`.
The server resolves the player's character, current cooldown, resource cost, and hit
result itself. Avoid `RequestAction(actionName, ...arbitraryArgs)` where the server
dispatches any string; it makes the validator as broad as the whole game.

## Validate before mutating

Validation order is cheap-to-expensive and context-first:

1. Is this player allowed to act? alive, not stunned, in range, on the right team/turn.
2. Does the payload have the expected shape and finite numbers?
3. Is the action possible now? cooldown elapsed, enough ammo/currency, target alive,
   target is an enemy, target in weapon range.
4. For aim-based combat, is the reported origin near the server's character position
   (with a small latency allowance), is the claimed point near the claimed target,
   and is static geometry clear between them?
5. Deduct the cost/mark the cooldown, apply the result once, then broadcast state.

Reject `NaN` and infinities:

```lua
if typeof(offeredGold) ~= "number" or not math.isfinite(offeredGold) then
	return false, "invalid_number"
end
if offeredGold <= 0 or offeredGold % 1 ~= 0 or offeredGold > MAX_TRADE then
	return false, "out_of_range"
end
```

Bounds on strings and array lengths matter; a valid type can still be 10 MB of text.
For item IDs, look up the server's catalog rather than accepting names/prices from the
client. For data stores, the same rules apply: no instances, finite numbers, valid
UTF-8 strings, bounded keys and array lengths.

## Token-bucket limiter

```luau
export type Bucket = { tokens: number, last: number }

local TokenBucket = {}
TokenBucket.__index = TokenBucket

export type TokenBucket = typeof(setmetatable({} :: {
	capacity: number,
	refillPerSecond: number,
	buckets: { [number]: Bucket },
}, TokenBucket))

function TokenBucket.new(capacity: number, windowSeconds: number): TokenBucket
	assert(capacity >= 1 and windowSeconds > 0)
	return setmetatable({
		capacity = capacity,
		refillPerSecond = capacity / windowSeconds,
		buckets = {},
	}, TokenBucket)
end

function TokenBucket:allow(userId: number): boolean
	local now = time()
	local bucket = self.buckets[userId]
	if not bucket then
		bucket = { tokens = self.capacity, last = now }
		self.buckets[userId] = bucket
	else
		local elapsed = now - bucket.last
		if elapsed > 0 then
			bucket.tokens = math.min(self.capacity, bucket.tokens + elapsed * self.refillPerSecond)
			bucket.last = now
		end
	end

	if bucket.tokens >= 1 then
		bucket.tokens -= 1
		return true
	end
	return false
end

function TokenBucket:remove(userId: number)
	self.buckets[userId] = nil
end

return TokenBucket
```

This follows the official token-bucket sample: `TokenBucket.new(capacity, windowSeconds)`
allows bursts up to capacity and refills at `capacity / windowSeconds` tokens per
second. Use one limiter per action or action group and remove entries on leave.
A single global bucket would let one spammy action starve every other action.

## Client-triggerable instances are remotes too

- `ProximityPrompt`: an exploiter can fire events even when `Enabled` is false, ignore
  `MaxActivationDistance`/`RequiresLineOfSight`, and send hold events without holding.
  Only `Triggered` has a server-side distance check in the engine; validate the rest
  yourself.
- `ClickDetector`: no server-side checks at all. Validate enabled state, player state,
  and distance.
- `DragDetector`: the engine checks dragging `Enabled`/`PermissionPolicy`, but not
  other properties; validate state and limit rate.
- Unanchored parts can be network-owned by a client, letting that client move them
  and bypass naive distance checks. Use anchored parts or explicit ownership plus
  server validation for critical interactions.

## Server-to-client broadcast is a gatekeeper role

If a client asks the server to broadcast an effect to everyone (spell flash, message,
alarm), validate and rate-limit per sender before `FireAllClients`. Otherwise one
player can flood every client with invalid data or effects. Send compact effect DTOs,
not arbitrary instances. Create the effect objects on each client.

## Streaming and network ownership

**Instance streaming.** With `StreamingEnabled`, `Workspace` parts/models are loaded
and unloaded around the player. A streamed-out instance is parented to `nil` on that
client and is not destroyed; local property changes can be lost when it returns.
Client scripts should tolerate late/missing workspace content. `Workspace:WaitForChild`
at a known point, `ModelStreamingMode.Atomic/Persistent/PersistentPerPlayer`,
`Player:RequestStreamAroundAsync`, and replication foci are the tools. Streaming
applies only to `Workspace` descendants, not `ReplicatedStorage`.

**Network ownership.** By default the server owns parts until the engine assigns
unanchored parts near a player to that client. Anchored parts are always server-owned.
`BasePart:SetNetworkOwner(player)` is a server call; `SetNetworkOwner(nil)` forces
server ownership, and `SetNetworkOwnershipAuto()` restores automatic behavior. Assign
the driver of a vehicle, not a passenger, as in the docs' `VehicleSeat` example; also
assign ownership of loose parts on the vehicle to the same player. Server-owning
everything removes responsiveness, so do it selectively for critical objects.

## Patterns from the open-source examples

- **Imperium** uses a named `ServerClient` / `ClientServer` folder per message
  (`BeginTurn`, `RollDice`, `PayFine`, `BuyDevelopment`, etc.), a `Round` object
  that owns whose turn it is, and a shared pure `IsTradeValid` that validates both
  sides' money, jail cards, and assets before a trade proceeds. It also passes typed
  client-view DTOs rather than raw game instances. Its remote names and round logic
  show how a turn-based game keeps ordering on the server.
- **Roblox Obby Tutorial** animates moving platforms with
  `workspace:GetServerTimeNow()` on clients while the server validates checkpoints and
  unlocked-world requests. The world menu's `GoWorld` handler checks that the
  requested world is an integer and within `0..unlocked` before calling
  `moveTo`. Good separation of smooth local motion from authoritative decisions.
- **Simple Roblox Game** separates an `AnimatedCoin` tag from a server-side invisible
  hitbox: the server owns spawning and collection; the client animates tagged parts
  via `CollectionService`. Caveat: using `Touched` on a server part for collection can
  fire repeatedly or in bursts; validate ownership, deduplicate, and rate-limit.

## Checklist for a remote

- [ ] One documented payload shape; player is the implicit first server argument.
- [ ] Server validates context, types, structure, finite values, ranges, distance,
  permissions, cooldown, and resource cost.
- [ ] Duplicate/replayed calls are idempotent or ignored by request ID.
- [ ] Rate limit is per player and action; cleanup exists on leave.
- [ ] Client only predicts presentation; server reply is compact and change-driven.
- [ ] No server-to-client `RemoteFunction` for GUI updates.
- [ ] Streaming and network ownership behavior considered for the data involved.
- [ ] Tested with two clients, bad input, latency, and packet loss.
