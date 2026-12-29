# Share Roblox UI state with a client store — Background

## Where UI state lives
On-screen containers hold UI objects displayed on a player's screen. All on-screen UI objects and code are stored and changed on the client. Gameplay state that matters (currency, items, progress) stays on the server; the client UI displays what the server replicates.

## A small store with a ModuleScript and a BindableEvent
`ModuleScript`s can store `BindableEvent`s and provide custom event handlers tied to the module's methods. The documented pattern keeps a `BindableEvent`, exposes `Switch.Changed = bindableEvent.Event`, and fires it when the state changes; other scripts `require` the module and connect to `Changed`.

`BindableEvent`s connect scripts on the same side of the client-server boundary. Tables passed through them are copied. For details see `use-roblox-bindable-events-within-one-side`.

## Server authority
Every piece of data sent from a client must be validated by the server before it is used, especially for remotes that grant rewards or modify progression. A UI store is a display cache, not a source of truth.

## Example (`--!strict`)
`ReplicatedStorage.CoinStore` (`ModuleScript`), required by client scripts:
```luau
--!strict
local CoinStore = {}
local changed = Instance.new("BindableEvent")
CoinStore.Changed = changed.Event

local coins: number? = nil -- nil until the first server value arrives
local revision = -1

function CoinStore.get(): number?
	return coins
end

function CoinStore.apply(newCoins: unknown, newRevision: unknown): ()
	if typeof(newCoins) ~= "number" or typeof(newRevision) ~= "number" then
		return
	end
	if newRevision <= revision then
		return -- stale or duplicate
	end
	coins, revision = newCoins, newRevision
	changed:Fire()
end

return CoinStore
```

One `LocalScript` in `StarterPlayerScripts` that feeds the store. The server sends `(coins, revision)` both through `CoinsUpdated` and as the reply to `GetCoins`.
```luau
--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CoinStore = require(ReplicatedStorage:WaitForChild("CoinStore")) :: any
local coinsUpdated = ReplicatedStorage:WaitForChild("CoinsUpdated") :: RemoteEvent
local getCoins = ReplicatedStorage:WaitForChild("GetCoins") :: RemoteFunction

coinsUpdated.OnClientEvent:Connect(CoinStore.apply) -- subscribe first

for attempt = 1, 3 do
	if CoinStore.get() ~= nil then
		break
	end
	local ok, c, r = pcall(getCoins.InvokeServer, getCoins)
	if ok then
		CoinStore.apply(c, r)
	end
	if CoinStore.get() == nil then
		task.wait(attempt)
	end
end
```

`LocalScript` inside a HUD `TextLabel`:
```luau
--!strict
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CoinStore = require(ReplicatedStorage:WaitForChild("CoinStore")) :: any
local label = script.Parent :: TextLabel

local function render()
	local coins = CoinStore.get()
	label.Text = if coins then string.format("Coins: %d", coins) else "Coins: ..."
end

local conn = CoinStore.Changed:Connect(render)
label.Destroying:Once(function()
	conn:Disconnect()
end)
render()
```

## Sources
- Roblox Creator Docs, User interface: https://create.roblox.com/docs/ui
- Roblox Creator Docs, Module scripts: https://create.roblox.com/docs/scripting/module
- Roblox Creator Docs, Bindable events and callbacks: https://create.roblox.com/docs/scripting/events/bindable
- Roblox Creator Docs, Remote events and callbacks: https://create.roblox.com/docs/scripting/events/remote
- Roblox Creator Docs, Securing the client-server boundary: https://create.roblox.com/docs/scripting/security/client-server-boundary

## Attribution
Based on the Roblox Creator Documentation pages listed above (https://github.com/Roblox/creator-docs), especially the custom events pattern with a `BindableEvent` in the module scripts guide. Prose is licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) and was adapted here; the documentation's code samples are under the MIT license.
