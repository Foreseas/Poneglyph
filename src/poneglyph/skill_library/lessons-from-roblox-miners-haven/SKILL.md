---
name: lessons-from-roblox-miners-haven
description: "Learn how the open-source Roblox factory tycoon Miner's Haven was built: machines as models with their own script, a placement module shared by client preview and server check, ore as physical parts simulated by the owner's client, a base saved as a list of item ids and positions, save guards that stop a failed load from overwriting data, very large numbers with suffixes and a rebirth price formula. Use to look up how a real game solved one of these problems in a tycoon, factory, sandbox or idle game with placed machines. A case study of another team's game: take single patterns for the person's own game, never the game itself."
metadata:
  version: "1.0.0"
  tags: "roblox-miners-haven, roblox, case-study, factory-tycoon, placement, rebirth, open-source, architecture"
  requires: "code-reading"
  example-task: "I am building a factory tycoon in Roblox where players place machines on a plot. How did a real, successful game save the base and keep hundreds of moving ores fast?"
  basis: "Source code of github.com/berezaa/minershaven at commit d5c8b41 (17 September 2019), Apache License 2.0; read in December 2026"
  not-checked: "the code was read, not run; the machine models and the scripts inside them are in the place file and were not read"
---

# Lessons from Miner's Haven

Miner's Haven by Andrew Bereza opened in 2015 and, by its readme, was played by over 16 million accounts. Players place droppers, conveyors, upgraders and furnaces on a plot; ore falls out, rides through the machines and is sold. In 2019 the place file was published under the Apache 2 licence, with the scripts extracted into `src` (about 27,500 lines).

The licence allows using the code in your own game. It does not allow using the name or the brand commercially. Take the engineering, not the game.

**Read this as a study, not as a design.** It answers "how did they solve it" for a person whose own game has a similar problem. Pick the pattern that fits their question. Do not rebuild Miner's Haven: its machines, ore, currencies, rebirth rules and feature list stay with that game, and the figures quoted below (line counts, prices, exponents) are facts about it, not values for another game.

It is a game from the time before modern tooling: a place file, big scripts, value objects, `_G`. Its solutions to the hard problems of the genre are still the ones in use.

## How it is laid out

- The **place file** is the project. Machines, maps and interface were built in Studio. `src` is an extract for reading.
- A few very large scripts: `Main` (1,379 lines, about thirty remote functions for buying, selling, placing, inventory, settings), `PlayerDataGuardian` (1,345 lines, loading and saving), the client `Placement` script (1,855 lines) and the shared `PlacementModule` (1,039 lines).
- State lives in **value objects under the player** (crystals, rebirths, save slot, own tycoon, active tycoon), in tables in `_G` (inventory per player name) and, for money, in a folder in `ServerStorage` that clients cannot see.
- Each machine is a **model with a hitbox, an item id and its own script**. The script is disabled in storage and switched on when the machine is placed. Adding a machine to the game means building one model; no central code changes.

## Placement

The same `PlacementModule` runs twice.

- **Client:** it snaps the preview to the grid, rotates in quarter turns, clamps to the walls of the plot, tests the grid boxes of the new item against those already placed, and moves the preview with a spring so that it wobbles into place.
- **Server:** `PlaceItem` is a remote function with the item name and a position. The server checks, in this order: the player may build here (owners can give friends build rights on their base), the item exists, the owner of the base has it in the inventory, and the position is free according to the server's own `CanPlace`. Only then it takes one item from the inventory, clones the model, switches its scripts on and parents it to the base. If any check fails, the clone is destroyed and the client gets `nil`.

The client's test is for feel. The server's test is the rule. Both use one module, so they cannot drift apart.

There is also a `PlaceMultiple` call and saved **layouts**: a player stores the arrangement of a base and places it again after a rebirth with one click. In a game where the base is rebuilt hundreds of times, this feature is not a luxury.

## Ore: let the owner's computer do the physics

Every ore is a real part that falls and slides. A busy base has hundreds of them. The server puts all ore of a base in one folder and, as each part appears, gives **network ownership to the owner of the base**:

```lua
workspace.DroppedParts.DescendantAdded:Connect(function(part)
	if part:IsA("BasePart") then
		local owner = ownerOfTycoon(part.Parent.Name)
		if owner then
			part:SetNetworkOwner(owner)
		end
	end
end)
```

(The sample is rewritten in current style; `ownerOfTycoon` stands for the game's own lookup.)

The player's own device now simulates their ore. The server only receives positions. Thirty bases with hundreds of parts each would otherwise bring the server to a halt. A client script on the owner's side also handles special machines such as teleporters.

The price: the owner's client can move its ore anywhere. The game limits what that is worth, because the value of ore is decided by server-side scripts in the machines, not by the client. If you copy the idea, keep it that way: the client may own the movement, never the worth.

## Saving a base

- The base is saved as a **list of records**: item id and six numbers, the position relative to a corner of the plot and the facing direction rounded to -1, 0 or 1. Not the models. A new player gets a default list.
- Loading rebuilds the base from the list on whichever plot the player gets.
- Several **save slots**; the client asks to load a slot through a remote function.
- Data from four older stores is still read for the first slot and converted. A live game never gets rid of its old formats.

### Guards that matter more than the format

- If loading fails, the player gets a `CriticalError` tag. `SaveData` returns at once for a tagged player. **A failed load can never overwrite a good save with empty data.** This is the single most important rule of the file.
- Nothing is saved until a `BaseDataLoaded` tag exists, and nothing while a rebirth is running.
- On leave: save, then clear the plot, the ore folder, the inventory table and the money object.
- On shutdown: every player gets a "shutting down" screen and a save, and the server is kept alive as long as the platform allows.
- Old purchases are honoured inside the save routine: when a game pass was retired, owners got its value back in premium currency once, with a flag in the save so that it happens only once.

## Very large numbers

Money grows past 10^100. One module, `MoneyLib`, turns numbers into short text with a long list of suffixes (k, M, B, T, qd, Qn …), caches the results, and holds the economy's formulas.

The **rebirth price** grows with the number of lives by a formula with three parts: a base of 2.5 × 10^19, a multiplier that steps up every 5, 25 and 500 lives, and an exponent that rises slowly and changes its curve after life 5,000. It is capped at 2.5 × 10^181, below the largest number a double can hold. Comments in the file record the tuning: "2/3 was TOO HIGH", "2/4 TOO LOW". The curve was found by trying. These constants are this game's tuning for its own economy. What transfers is the method: the price formula in one module, a cap below the limit of a double, and tuning by trial.

Players with far more money than the price **skip lives**: one rebirth counts as several. Without that, rich players would have to click through thousands of rebirths.

## Rebirth

The handler checks the price on the server, sets a `Rebirthing` tag, clears the ore and removes machines by tier (some survive), raises the life counter and rolls a reward item whose chance and minimum life are stored in the item. Skipped lives go to leaderboards in ordered data stores, one per day and one for all time.

## The long tail

About half of the script names are not the core loop: daily rewards with a login streak, codes, mystery boxes that appear on the map, seasonal events, a lottery, a tutorial of 1,692 lines, a welcome-back screen, gamepad and console support, permissions for friends, private islands, analytics. That is what four years of a live game look like. The lesson is not to build this list. It is to expect such additions: when one is asked for, give it its own module and one place in the save.

## What to take, what to leave

**Take, when it fits:**

- Machines as self-contained models: when builders add many items in Studio and each behaves on its own. Across hundreds of models this is hard to change later; code in files, attached by tag, is the other way.
- One placement module for client preview and server check: any game where players place things.
- Client ownership of physics with the value kept on the server: when many loose parts would overload the server and their movement decides nothing. Not where a position itself wins something.
- The base as a compact list, and the load-failed flag that blocks saving: any game that saves what players built.
- Layouts and life skips: only when the loop makes players rebuild or repeat often.
- Formulas in one module: any game with an economy.

**Leave:** `_G` tables and player names as keys (use modules and `UserId`); value objects as the main state; remote functions for everything; `spawn`, `wait`, `userId`, old ray calls; saving with plain `SetAsync` and no session lock.

## Sources

- [berezaa/minershaven](https://github.com/berezaa/minershaven): `README.md`, `src/ServerScriptService/Main/init.server.lua`, `PlayerDataGuardian/init.server.lua`, `PlayerDataGuardian/DataLib.lua`, `Main/RebirthHandler.server.lua`, `src/ReplicatedStorage/PlacementModule.lua`, `MoneyLib.lua`
- Roblox Creator Docs: [Network ownership, movement validation, and physics](https://create.roblox.com/docs/scripting/security/network-ownership)
