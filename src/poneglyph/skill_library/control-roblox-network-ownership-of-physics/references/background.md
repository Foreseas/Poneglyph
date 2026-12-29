# Control Roblox network ownership of physics: background

## Result format
An assembly ownership plan listing each unanchored mechanism (vehicles, balls, hazards, loose props), its assigned owner (auto, specific driver `Player`, or `nil` server), and any `Anchored` transitions.

## Code example (Luau `--!strict`)
```luau
--!strict
-- ModuleScript in ServerScriptService: safely assign VehicleSeat network ownership to the driver
local Players = game:GetService("Players")

type Cargo = { [BasePart]: { RBXScriptConnection } }

local carriedBy: { [BasePart]: boolean } = {}

local function setPartOwner(part: BasePart, owner: Player?)
	if not part:CanSetNetworkOwnership() then
		return
	end
	if owner then
		part:SetNetworkOwner(owner)
	else
		part:SetNetworkOwnershipAuto()
	end
end

local function disconnectAll(conns: { RBXScriptConnection })
	for _, c in conns do
		c:Disconnect()
	end
	table.clear(conns)
end

local function onUnanchored(part: BasePart, apply: () -> ()): RBXScriptConnection
	return part:GetPropertyChangedSignal("Anchored"):Connect(function()
		if not part.Anchored then
			apply()
		end
	end)
end

local function bindVehicleSeatOwnership(vehicleSeat: VehicleSeat)
	local cargo: Cargo = {}
	local conns: { RBXScriptConnection } = {}

	local function currentDriver(): Player?
		local occupant = vehicleSeat.Occupant
		local character = occupant and occupant.Parent
		if character and character:IsA("Model") then
			return Players:GetPlayerFromCharacter(character)
		end
		return nil
	end

	local function sync()
		local driver = currentDriver()
		setPartOwner(vehicleSeat, driver)
		for part in cargo do
			setPartOwner(part, driver)
		end
	end

	local function unload(part: BasePart)
		local own = cargo[part]
		if not own then
			return
		end
		cargo[part] = nil
		carriedBy[part] = nil
		disconnectAll(own)
		setPartOwner(part, nil)
	end

	-- Call load/unload from server-side cargo detection, never on client say-so.
	local function load(part: BasePart): boolean
		if carriedBy[part] or not vehicleSeat:IsDescendantOf(workspace) or not part:IsDescendantOf(workspace) then
			return false
		end
		carriedBy[part] = true
		cargo[part] = {
			onUnanchored(part, function()
				setPartOwner(part, currentDriver())
			end),
			part.AncestryChanged:Connect(function()
				if not part:IsDescendantOf(workspace) then
					unload(part)
				end
			end),
		}
		setPartOwner(part, currentDriver())
		return true
	end

	local function unbind()
		disconnectAll(conns)
		for part in cargo do
			unload(part)
		end
		setPartOwner(vehicleSeat, nil)
	end

	table.insert(conns, vehicleSeat:GetPropertyChangedSignal("Occupant"):Connect(sync))
	table.insert(conns, onUnanchored(vehicleSeat, sync))
	table.insert(conns, vehicleSeat.AncestryChanged:Connect(function()
		if not vehicleSeat:IsDescendantOf(workspace) then
			unbind()
		end
	end))
	sync()
	return { load = load, unload = unload, unbind = unbind }
end

local function lockCriticalAssemblyToServer(part: BasePart): RBXScriptConnection
	local function apply()
		if part:CanSetNetworkOwnership() then
			part:SetNetworkOwner(nil)
		end
	end
	apply()
	return onUnanchored(part, apply)
end

return {
	bindVehicleSeatOwnership = bindVehicleSeatOwnership,
	lockCriticalAssemblyToServer = lockCriticalAssemblyToServer,
}
```

## Additional note on `CanSetNetworkOwnership()`
`BasePart:CanSetNetworkOwnership()` returns `(boolean, string)` — you can log the second value (reason) when debugging why a part cannot switch ownership.

## Sources
- Roblox Creator Docs, Network ownership: https://create.roblox.com/docs/physics/network-ownership
- Roblox Creator Docs, BasePart: https://create.roblox.com/docs/reference/engine/classes/BasePart
