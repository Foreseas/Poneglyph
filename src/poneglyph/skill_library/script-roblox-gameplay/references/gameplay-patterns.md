# Gameplay patterns and API notes

## Character and Humanoid

Typical lifecycle:

```lua
local function onPlayerAdded(player: Player)
	player.CharacterAdded:Connect(function(character: Model)
		local humanoid = character:WaitForChild("Humanoid") :: Humanoid
		local root = character:WaitForChild("HumanoidRootPart") :: BasePart

		applyAuthoritativeStats(player, humanoid)
		local died = humanoid.Died:Connect(function()
			-- award, respawn scheduling, round elimination, etc.
		end)
		character.AncestryChanged:Connect(function(_, parent)
			if not parent then
				died:Disconnect()
			end
		end)
	end)
end
```

Prefer `humanoid.Died` over polling health. Verify `humanoid.Health > 0` on actions;
a dead character may still exist briefly. A `Humanoid` may be R6 or R15; do not assume
R15-only parts unless the project owns the rig. Use `Humanoid:GetState()` and
`Humanoid:SetStateEnabled` when relevant. NPCs without movement do not need a
Humanoid at all; `AnimationController` may be enough and is much cheaper.

Movement:

- `Humanoid.WalkSpeed` is studs/second. Apply additive modifiers from a single
  computed base rather than repeatedly adding to the current value (which compounds
  after respawn).
- `JumpPower` is used when `UseJumpPower` is true; otherwise `JumpHeight` is used.
  Set the flag deliberately when changing jump stats.
- `Humanoid:Move(direction, relativeToCamera)` is for controlling a character from
  code. For player input, Roblox's default controls already produce movement.
- `character:PivotTo(cframe)` moves the whole model. After teleporting, set
  `root.AssemblyLinearVelocity = Vector3.zero` and angular velocity to zero.
- Do not set `WalkSpeed` or `JumpHeight` on the client as the authoritative value.
  The client can apply a local prediction, but server state must win on conflict.

## Validating an ability or attack

Server checks, in order:

1. **Actor**: `player.Character` exists, `Humanoid.Health > 0`, current state allows
   the action (not stunned, reloading, dashing, or mid-attack).
2. **Input**: ability ID exists; aim is a finite `Vector3`; optional request ID is a
   bounded string/number; string lengths and array sizes are capped.
3. **Cooldown/cost**: `now - lastUse >= cooldown`, enough stamina/ammo/currency.
   Record `lastUse` only after validation passes enough to consume the action.
4. **Target/geometry**: the claimed hit point is within an allowance of the target's
   server-side position; target is alive, a valid enemy, not self; static obstruction
   ray is clear. Allow latency tolerance, not unlimited distance.
5. **Apply once**: deduct cost, set cooldown, apply damage with a server-side amount.
   A duplicate `requestId` returns the prior result rather than applying again.

For ray-based attacks, `Workspace:Raycast(origin, direction, params)` returns a
`RaycastResult` or `nil`. The direction's magnitude is the ray length; the maximum is
15,000 studs. `RaycastParams.FilterType` is `Exclude` or `Include`, with
`FilterDescendantsInstances` naming the relevant parts. Exclude the attacker's own
character and cosmetic non-colliding parts. For melee/hitbox queries, use
`Workspace:GetPartBoundsInBox`, `GetPartsInPart`, or `GetPartBoundsInRadius` with
`OverlapParams`, then filter to live enemy humanoids and remove duplicates. Always
check range and line of sight; a client-supplied hit list is not proof.

## Round or match state

Imperium's `Round.luau` is a concrete example: a round owns `Participants`,
`CurrentParticipant`, `Turn`, `Started`, and `IsPaused`. Its `StartNextParticipantTurn`
walks participants in index order, skips disconnected players, and listens only for
the current participant's `RollDice`, `UseGetOutOfJailFreeCard`, `PayFine` actions.
That structure prevents a player from moving on someone else's turn. The file also
shows why you should tighten a learning prototype: it uses a `task.wait()` loop for
the turn timeout, waits forever while no participants exist, and connects/clears a
list of remotes per turn.

A cleaner turn skeleton:

```lua
local Round = {}
Round.__index = Round

function Round:beginTurn()
	self.turnToken += 1
	local token = self.turnToken
	self.deadline = time() + self.turnSeconds
	self:notifyTurnChanged()
	self:scheduleTimeout(token)
end

function Round:submit(player: Player, action: string, payload)
	if not self.active or player ~= self.currentPlayer then
		return false
	end
	if time() > self.deadline then
		self:advanceTurn()
		return false
	end
	-- validate action belongs to this turn, apply, then advance if turn-ending
end

function Round:scheduleTimeout(token: number)
	task.delay(self.turnSeconds, function()
		if token == self.turnToken and self.active then
			self:advanceTurn()
		end
	end)
end
```

Keep `advanceTurn` idempotent for the same token; a player action and the timeout can
race. On player leave, advance immediately if it was their turn. On round end,
invalidate the token, disconnect round-scoped handlers, and clear participant state.

## Inventories, shops, and trading

- Store a schema you can validate: for example `{ [itemId: string]: number }` with
  integer counts and item IDs drawn from a server catalog.
- For a buy: verify item exists and is for sale, price comes from the server catalog,
  quantity is a finite positive integer, balance is sufficient, and inventory cap
  allows it. Then deduct and add in one synchronous step. Emit one change event.
- For a trade: validate both players' offers against their current server state
  before either side changes; then commit both and mark the trade accepted. Consider
  a short lock so neither can spend the offered item elsewhere during confirmation.
  Remove/mark consumed offers immediately.
- Use a server-owned RNG (`Random.new()`) and a table of weights. Roll once, do not
  re-roll on a failed save, and make rewards idempotent by action/request ID.
- `leaderstats` values are convenient replicated numbers for scoreboards, not a
  security boundary and not a substitute for per-player data tables.

The Simple Roblox Game's `ShopManager.processPurchase` demonstrates the right basic
idea: the server looks up `itemId` in `SHOP_ITEMS`, computes the cost from the
player's purchase count, checks coins, deducts, records the purchase, and applies
the upgrade. Its pure `Logic` functions in `CoinManager` show how to make rules
testable without Roblox. Its upgrade application uses `+=`; a robust version stores
the base stats and recomputes on respawn so repeated application does not compound.

## Checkpoints and obstacle courses

The obby tutorial keeps `data[player] = { unlocked, world, stage }` on the server.
`setupCheckpoint` advances `stage` only when `d.world == world and d.stage == n`;
the server's `GoWorld` handler accepts only an integer `0 <= world <= d.unlocked`.
That is the essential pattern: checkpoints are ordered, and unlocks are verified
server-side.

For smooth moving platforms, the client derives positions from
`workspace:GetServerTimeNow()` and the part's period/phase values. The server does
not tween and replicate each frame. If a platform carries the player, the client can
move the character relative to it or assign network ownership; validate any
failure/kill outcome on the server.

Avoid scanning every player on `Heartbeat` for a fall check when a character
`Touched` or a descending `Humanoid.StateChanged`/position check at a modest rate
can do the job. If a low-frequency check is needed, iterate players but keep the
work tiny and measure.

## Test cases worth automating or scripting

- Ability pressed during stun/death/cooldown: no cost, no damage.
- Two simultaneous attacks on the same target: canonical health never below zero;
  death/reward fires once.
- Player dies mid-dash; old timer must not apply damage after respawn.
- Player disconnects on their turn; round advances and does not hang.
- Trade where one player spends an offered item before confirmation: rejected, no
  half-commit.
- `NaN`, `-1`, `0`, fractional quantity, huge string, spoofed instance in payload.
- Checkpoints touched out of order or from another world: ignored.
