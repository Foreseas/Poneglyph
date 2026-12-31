---
name: stream-roblox-worlds
description: "Use instance streaming in a large Roblox world: StreamingEnabled and its radius settings, client code that survives missing parts, atomic and persistent models, loading an area before a teleport, pause behaviour, distant scenery with level of detail and converting an old place. Use for big maps, memory crashes on phones and nil errors on the client after turning streaming on."
metadata:
  version: "1.0.0"
  tags: "roblox-streaming, roblox, streamingenabled, instance-streaming, persistent-model, requeststreamaroundasync, large-map"
  requires: "code-reading, code-editing"
  example-task: "After I enabled StreamingEnabled my Roblox client scripts error with nil parts. Fix them."
  basis: "Roblox Creator Docs (state of 2026-12-31)"
  not-checked: "code samples were not run in Roblox Studio"
---

# Stream Roblox worlds

With streaming the client holds only the parts near the player. That is what makes large maps run on phones. The price: on the client, a part in `Workspace` may not exist yet, may vanish and may come back as a new instance.

## Settings on Workspace

| Property | Meaning |
| --- | --- |
| `StreamingEnabled` | on or off; set in Studio, not by script |
| `StreamingMinRadius` | everything inside is loaded with highest priority |
| `StreamingTargetRadius` | loaded if memory and network allow; start around 500 to 1,000 studs and measure |
| `StreamingIntegrityMode` | what happens if the area under the player is missing; `PauseOutsideLoadedArea` stops the character from falling through unloaded ground |
| `StreamOutBehavior` | `LowMemory` removes far parts only when memory is short, `Opportunistic` removes everything beyond the target radius |
| `ModelStreamingBehavior` | `Improved` sends models only when needed; use it for new places |

A larger radius is not better. It costs memory and join time. Show far scenery with level of detail instead.

## What the client may assume

The server always sees everything. Only client code has to change.

- `ReplicatedStorage`, `ReplicatedFirst`, `Lighting` and the player's own character are not streamed.
- In `Workspace`: never write `workspace.Map.Door` in a LocalScript. Use `WaitForChild` with a time limit for things near the spawn, and events for everything else.
- A streamed-out part is removed from the client. A reference you kept points to a dead instance; connections to it are gone.

The stable pattern is a tag and two signals:

```lua
-- Client: react to every tagged object that streams in or out.
-- The tag "Coin" and the spin are placeholders for this game's own tag and behaviour.
local CollectionService = game:GetService("CollectionService")

local spinning: { [Instance]: RBXScriptConnection } = {}

local function onAdded(coin: Instance)
	spinning[coin] = game:GetService("RunService").RenderStepped:Connect(function(dt)
		(coin :: BasePart).CFrame *= CFrame.Angles(0, dt * 2, 0)
	end)
end

local function onRemoved(coin: Instance)
	local connection = spinning[coin]
	if connection then
		connection:Disconnect()
		spinning[coin] = nil
	end
end

CollectionService:GetInstanceAddedSignal("Coin"):Connect(onAdded)
CollectionService:GetInstanceRemovedSignal("Coin"):Connect(onRemoved)
for _, coin in CollectionService:GetTagged("Coin") do
	onAdded(coin)
end
```

## Models: all or nothing

Set `Model.ModelStreamingMode`:

- `Atomic`: all parts of the model arrive and leave together. Use it for doors, vehicles, machines, everything a script treats as one thing.
- `Persistent`: sent at join and never removed. Use it for the few things every client always needs, such as the lobby floor or a round controller model. Each one costs memory on every device, so keep the list short.
- `PersistentPerPlayer`: persistent only for players added with `model:AddPersistentPlayer(player)`, for example the player's own plot.
- Default (`Nonatomic`): parts come one by one. Fine for scenery.

Parts that are welded together stream together as one assembly anyway.

## Moving a player far away

Load the target first, otherwise the player falls or sees the world build up:

```lua
local function teleportTo(player: Player, target: CFrame)
	local ok = pcall(function()
		player:RequestStreamAroundAsync(target.Position, 5) -- 5 = time limit in seconds, an example value
	end)
	local character = player.Character
	if character then
		character:PivotTo(target)
	end
	return ok
end
```

For a cutscene or a spectator camera far from the character set `player.ReplicationFocus` to a part at that place, and set it back to `nil` afterwards.

## Pause and far scenery

- When the area is not ready, Roblox pauses the player and shows a notice. `Player.GameplayPaused` tells your scripts; with `GuiService:SetGameplayPausedNotificationEnabled(false)` you can show your own.
- For buildings and mountains far away set `Model.LevelOfDetail`. `StreamingMesh` shows a rough mesh of a streamed-out model. The newer `SLIM` mode (beta in December 2026) renders better stand-ins for static models and far avatars; it needs a published place.
- Put scenery into models by area. A level-of-detail mesh of one huge model helps less than twenty of medium size.

## Converting an old place

1. Turn streaming on in a copy. Play with the client output open.
2. Fix every `nil` error in LocalScripts with the patterns above. Search for `workspace.` and `:FindFirstChild` in client code.
3. Mark script-driven models `Atomic`, the few global ones `Persistent`.
4. Add `RequestStreamAroundAsync` to every teleport and spawn change.
5. Test on a real phone with a slow connection, and compare client memory before and after.

## Sources

- Roblox Creator Docs: [Instance streaming](https://create.roblox.com/docs/workspace/streaming),
  [Techniques and conversion](https://create.roblox.com/docs/workspace/streaming/techniques),
  [SLIM](https://create.roblox.com/docs/workspace/streaming/slim),
  [Player](https://create.roblox.com/docs/reference/engine/classes/Player) (RequestStreamAroundAsync, ReplicationFocus)
