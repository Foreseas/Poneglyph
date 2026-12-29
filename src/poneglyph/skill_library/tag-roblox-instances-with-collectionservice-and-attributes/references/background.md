# Tag Roblox instances with CollectionService and attributes — Background

## Tags and CollectionService
`CollectionService` manages groups of instances with tags. Tags are strings applied to instances; they replicate from the server to the client and are serialized when places are saved. The main use is registering instances with tags that extend their behaviour: if the same script is added to many instances, a `CollectionService` script may be better. Tags can be managed in Studio in the Tags section of the Properties window.

### Replication and streaming
- All tags on an instance replicate at the same time. If the client sets a tag and the server later adds or removes a different tag on the same instance, the client's local tags are overwritten.
- In `StreamingEnabled` places, instances unload when they leave the client's streamed area; when they re-enter, properties and tags are re-synchronized from the server, which can overwrite changes made by LocalScripts.
- Stream-out parents the instance to `nil`, so the added/removed tag signals fire on stream in/out like real spawns and removals.

### Methods
| Method | Notes |
| --- | --- |
| `CollectionService:AddTag(instance, tag)` | Does nothing if already applied; fires the added signal for that tag |
| `CollectionService:RemoveTag(instance, tag)` | Fires the removed signal; clean up resources for the tag |
| `CollectionService:HasTag(instance, tag)` | Single-tag check |
| `CollectionService:GetTags(instance)` | All tags; inefficient for checking one tag |
| `CollectionService:GetTagged(tag)` | Tagged descendants of the DataModel, no guaranteed order; tagged instances outside the DataModel are not returned |
| `CollectionService:GetInstanceAddedSignal(tag)` | Fires when the tag is assigned inside the DataModel or a tagged instance is added to the DataModel; same signal object per tag; combine with `GetTagged` |
| `CollectionService:GetInstanceRemovedSignal(tag)` | Fires when the tag is removed or a tagged instance leaves the DataModel; use for cleanup |
| `CollectionService:GetAllTags()` | Tags with at least one tagged instance in the DataModel |
| `CollectionService:CreateCollection(query, root?)` | Live `Collection` defined by a query; root defaults to `Workspace` |
| `Instance:AddTag`, `RemoveTag`, `HasTag`, `GetTags` | Instance-level equivalents |

Deprecated: `CollectionService:GetCollection(class)` and the events `ItemAdded` and `ItemRemoved`. Tag the intended objects first, then use `GetTagged(tag)`, `GetInstanceAddedSignal(tag)` and `GetInstanceRemovedSignal(tag)`.

### Events
`CollectionService.TagAdded(tag)` fires when a tag goes from unused to used; `TagRemoved(tag)` fires when the last instance with the tag leaves or loses it. Both fire once per tag lifetime, not per instance, and fire deferred at the next resumption point. For each instance, use the added/removed signals.

### Memory
Tag behaviour often uses connections or tables. Clean them up when calling `RemoveTag`, when destroying the instance, or in the removed signal handler.

## Attributes
Attributes are custom properties defined by the creator. They can be created, edited and deleted in Studio or by script, are saved with the place and assets, and replicate so clients can access changes.

| API | Notes |
| --- | --- |
| `Instance:SetAttribute(name, value)` | Creates the attribute if missing; `nil` removes it |
| `Instance:GetAttribute(name)` | Value, or `nil` if not assigned |
| `Instance:GetAttributes()` | Dictionary of names to non-`nil` values |
| `Instance.AttributeChanged` | Fires for any attribute change, including removal; passes the name |
| `Instance:GetAttributeChangedSignal(name)` | Fires only for that attribute, no parameters; same signal per object and name |
| `Instance:GetPropertyChangedSignal(name)` | Property equivalent |

Name limits: alphanumeric characters plus periods, hyphens, slashes and underscores; no spaces or symbols such as @, ~, !; 100 characters or less; not starting with `RBX` unless set by a Roblox core script. Unsupported value types throw an error.

Supported attribute types: string, boolean, number, `UDim`, `UDim2`, `BrickColor`, `Color3`, `Vector2`, `Vector3`, `CFrame`, `NumberSequence`, `ColorSequence`, `NumberRange`, `Rect`, `Font`.

### Replication order
The engine does not guarantee the order in which objects and changes replicate from server to client, so use `WaitForChild` on clients and change signals rather than assuming a change has arrived. Changes of the same type generally do arrive in order.

## Full standalone example (`--!strict`)
```luau
--!strict
-- Server Script in ServerScriptService.
-- Parts tagged "DamageZone" damage touching humanoids; the "Damage" attribute sets the amount.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local TAG = "DamageZone"
local DEFAULT_DAMAGE = 10
local MAX_DAMAGE = 100 -- example cap
local COOLDOWN = 1 -- example seconds
local MARGIN = Vector3.new(1, 1, 1) -- tolerance for contact

local connections: { [Instance]: { RBXScriptConnection } } = {}

local function readDamage(part: Instance): number
	local value = part:GetAttribute("Damage")
	if typeof(value) == "number" and value >= 0 and value < math.huge then
		return math.min(value, MAX_DAMAGE)
	end
	return DEFAULT_DAMAGE
end

local function onAdded(instance: Instance): ()
	-- Only anchored (server-owned) zones inside Workspace.
	if not instance:IsA("BasePart") or connections[instance] ~= nil then
		return
	end
	if not instance:HasTag(TAG) or not instance:IsDescendantOf(Workspace) then
		return
	end
	if not instance.Anchored then
		warn("DamageZone ignored, not anchored:", instance:GetFullName())
		return
	end
	local lastHit: { [Humanoid]: number } = {}

	local touched = instance.Touched:Connect(function(hit: BasePart)
		if not instance:HasTag(TAG) or not instance.Anchored then
			return
		end
		local character = hit:FindFirstAncestorWhichIsA("Model")
		if character == nil or Players:GetPlayerFromCharacter(character) == nil then
			return
		end
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		if humanoid == nil or humanoid.Health <= 0 then
			return
		end
		local now = os.clock()
		local last = lastHit[humanoid]
		if last ~= nil and now - last < COOLDOWN then
			return
		end
		local params = OverlapParams.new()
		params.IncludeInstances = { character }
		params.MaxParts = 1
		if #Workspace:GetPartBoundsInBox(instance.CFrame, instance.Size + MARGIN, params) == 0 then
			return
		end
		for other, t in lastHit do
			if now - t >= COOLDOWN then
				lastHit[other] = nil
			end
		end
		lastHit[humanoid] = now -- before applying damage
		humanoid:TakeDamage(readDamage(instance))
	end)

	local changed = instance:GetAttributeChangedSignal("Damage"):Connect(function()
		print(instance:GetFullName(), "Damage =", readDamage(instance))
	end)
	connections[instance] = { touched, changed }
end

local function onRemoved(instance: Instance): ()
	local list = connections[instance]
	if list ~= nil then
		for _, connection in list do
			connection:Disconnect()
		end
		connections[instance] = nil
	end
end

CollectionService:GetInstanceAddedSignal(TAG):Connect(onAdded)
CollectionService:GetInstanceRemovedSignal(TAG):Connect(onRemoved)
for _, instance in CollectionService:GetTagged(TAG) do
	onAdded(instance)
end
```

If you defer a call to `onAdded` or yield inside it, check `HasTag` again afterwards. The bounds check is approximate for rotated or non-box shapes. Pre-tagged zones stored outside `Workspace` are skipped until they are added again.

## Sources
- Roblox Creator Docs, Properties and attributes: https://create.roblox.com/docs/scripting/attributes
- Roblox Engine API Reference, CollectionService: https://create.roblox.com/docs/reference/engine/classes/CollectionService
- Roblox Engine API Reference, Instance: https://create.roblox.com/docs/reference/engine/classes/Instance
- Roblox Creator Docs, Properties window (instance tags and attributes): https://create.roblox.com/docs/studio/properties
- Roblox Creator Docs, Network ownership: https://create.roblox.com/docs/physics/network-ownership
- Roblox Creator Docs, Client-server boundary: https://create.roblox.com/docs/scripting/security/client-server-boundary

Attribution: prose adapted from Roblox's Properties and attributes guide and the other Roblox Creator Documentation pages listed above (https://github.com/Roblox/creator-docs), licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). The code examples were written for this skill and follow the general pattern shown in the CollectionService reference (connect the added and removed signals, then handle instances already returned by `GetTagged`); the repository licenses its own code samples under MIT.
